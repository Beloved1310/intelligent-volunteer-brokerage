"""Tests for the non-functional requirements (NFR1-NFR14). They test the engine,
its data files and its layering, never the interface. Run with:
    python -m unittest discover tests -v
"""
import ast
import json
import random
import re
import tempfile
import time
import unittest
from pathlib import Path

from brokerage import (BrokerageService, ConceptMap, JsonCatalogue, Retrieval, Session, broker,
                       interpret, load_catalogue, present, run_scenario)
from brokerage.evaluation import evaluate_all, load_scenarios
from brokerage.knowledge import DEFAULT_MAP, load_raw_catalogue, parse_opportunity
from brokerage.model import (EXCLUDED, FACT_FIELDS, MISSING, NOT_RECORDED, PASS, UNKNOWN,
                             UNSUPPORTED)
from brokerage.ranking import load_policy

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "brokerage"
CATALOGUE = load_catalogue()
SCENARIOS = {s["id"]: s for s in load_scenarios()}
CASE_A = SCENARIOS["case_a"]["steps"][0]["statement"]
CASE_B = SCENARIOS["case_b"]["steps"][1]["statement"]
KINDS = {"supplied", "derived", "inferred", "missing", "not applicable"}


def all_steps():
    for sc in SCENARIOS.values():
        yield from run_scenario(sc, CATALOGUE).steps


class AllowEverything:
    """A stand-in for a future semantic retriever that proposes every opportunity."""
    name = "permissive"

    def retrieve(self, catalogue, vol):
        return [Retrieval(o, DEFAULT_MAP.opportunity_concepts(o), [], True,
                          "Proposed by a stand-in semantic retriever.", self.name)
                for o in catalogue]


class NFR1_Explainability(unittest.TestCase):
    def test_every_recommendation_has_a_traceable_reason(self):
        for step in all_steps():
            for r in present(step.result)["recommended"]:
                c = r["coordinator"]
                self.assertTrue(r["headline"] and c["why_matched"], r["id"])
                self.assertTrue(c["constraints_checked"] and c["rank_reason"], r["id"])

    def test_score_is_never_shown_without_its_parts(self):
        for step in all_steps():
            for r in present(step.result)["recommended"]:
                sb = r["coordinator"]["score_breakdown"]
                self.assertAlmostEqual(sum(p["contributes"] for p in sb["parts"]), sb["score"],
                                       delta=0.011)
                self.assertTrue(sb["explained"].startswith(f"{sb['score']:.2f} = "))


class NFR2_EvidenceIntegrity(unittest.TestCase):
    def test_every_value_is_labelled_with_its_kind(self):
        it = present(broker(interpret(CASE_A), CATALOGUE))["interpretation"]
        for row in it["hard"] + it["preferences"] + it["unknown"]:
            self.assertIn(row["kind"], KINDS, row)
        for opp in BrokerageService().meta()["catalogue"]:
            for a in opp["attributes"]:
                self.assertIn(a["kind"], KINDS, a)

    def test_four_kinds_are_distinguished(self):
        it = present(broker(interpret(CASE_A), CATALOGUE))["interpretation"]
        kinds = {r["field"]: r["kind"] for r in it["hard"]}
        self.assertEqual(kinds["online"], "supplied")      # "Online is fine"
        self.assertEqual(kinds["in_person"], "inferred")   # from the travel limit
        self.assertEqual(it["preferences"][0]["kind"], "derived")  # concept from their words
        cafe = next(o for o in BrokerageService().meta()["catalogue"] if o["id"] == "community_cafe_host")
        mode = next(a for a in cafe["attributes"] if a["name"] == "mode")
        self.assertEqual(mode["kind"], "derived")          # record says only "1 mile"
        self.assertTrue(any(u["kind"] == "missing" for u in
                            present(broker(interpret("I like reading."), CATALOGUE))
                            ["interpretation"]["unknown"]))

    def test_inference_never_presented_as_provider_fact(self):
        """A derived listing fact may be mentioned only together with the word 'derived'."""
        for step in all_steps():
            for a in step.result.assessments:
                if a.opportunity.attr("mode").provenance != "derived":
                    continue
                texts = [c.detail for c in a.checks]
                if a.rank:
                    rec = (present(step.result)["recommended"] + present(step.result)["also_viable"])
                    texts += [r["headline"] for r in rec if r["id"] == a.opportunity.id]
                for t in texts:
                    if "in person" in t.lower():
                        self.assertIn("derived", t, t)


class NFR3_Uncertainty(unittest.TestCase):
    def test_unknown_never_becomes_pass(self):
        """Invariant over every step of every scenario."""
        for step in all_steps():
            vol = step.result.profile
            for a in step.result.assessments:
                for c in a.checks:
                    if c.status != PASS:
                        continue
                    for u in c.uses:
                        if u in FACT_FIELDS:
                            self.assertTrue(vol.fact(u).known, f"{a.opportunity.id}:{c.name}")
                        if u.startswith("credential."):
                            self.assertEqual(vol.credential(u.split(".", 1)[1]).value, "verified")
                    for name in c.opp_uses:
                        self.assertNotEqual(a.opportunity.attr(name).provenance, NOT_RECORDED,
                                            f"{a.opportunity.id}:{c.name}:{name}")

    def test_every_unknown_reaches_the_coordinator_with_an_action(self):
        for step in all_steps():
            for r, a in zip(present(step.result)["recommended"], step.result.recommended):
                c = r["coordinator"]
                for chk in a.unknowns:
                    self.assertIn(chk.detail, c["uncertain"])
                    self.assertIn(chk.action, c["actions_before_referral"])


class NFR4_DeterministicFeasibility(unittest.TestCase):
    def test_retrieval_cannot_override_feasibility(self):
        vol = interpret(CASE_A)
        r = broker(vol, CATALOGUE, retriever=AllowEverything())
        self.assertEqual(r.by_id("conversation_partner").category, EXCLUDED)  # 5 > 3 miles
        self.assertEqual(r.by_id("community_cafe_host").category, EXCLUDED)   # daytime
        for a in r.recommended:
            self.assertFalse(a.failures)
            self.assertTrue(a.bridges)   # every recommendation has evidence of fit

    def test_proposal_without_evidence_is_not_recommended(self):
        r = broker(interpret(CASE_A), CATALOGUE, retriever=AllowEverything())
        self.assertEqual(r.by_id("food_parcel_packer").category, UNSUPPORTED)
        self.assertNotIn("food_parcel_packer", [a.opportunity.id for a in r.recommended])

    def test_checks_are_the_same_whoever_proposes(self):
        vol = interpret(CASE_A)
        default = broker(vol, CATALOGUE)
        permissive = broker(vol, CATALOGUE, retriever=AllowEverything())
        for a in default.assessments:
            if a.candidate:
                self.assertEqual([(c.name, c.status) for c in a.checks],
                                 [(c.name, c.status) for c in permissive.by_id(a.opportunity.id).checks])


class NFR5_SeparationOfConcerns(unittest.TestCase):
    # Each layer may import only the layers listed (relative imports inside brokerage/).
    ALLOWED = {
        "model": set(),
        "knowledge": {"model"},
        "interpret": {"model", "knowledge"},
        "retrieval": {"model", "knowledge"},
        "feasibility": {"model", "knowledge"},
        "relevance": {"model", "knowledge"},
        "ranking": {"model", "knowledge"},
        "explain": {"model", "knowledge", "ranking"},
        "baseline": {"model", "knowledge"},
        "pipeline": {"model", "knowledge", "retrieval", "feasibility", "relevance", "ranking"},
        "simulation": {"model", "knowledge", "interpret", "retrieval", "pipeline", "ranking",
                       "explain", "baseline"},
        "evaluation": {"model", "knowledge", "simulation"},
        "service": {"model", "evaluation", "explain", "knowledge", "ranking", "simulation"},
    }

    @staticmethod
    def imports(path):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        return {(n.module or "").split(".")[0] if n.level == 0 else (n.module or "")
                for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}, tree

    def test_layer_dependencies(self):
        for mod, allowed in self.ALLOWED.items():
            found, tree = self.imports(PKG / f"{mod}.py")
            internal = {n.module for n in ast.walk(tree)
                        if isinstance(n, ast.ImportFrom) and n.level == 1}
            self.assertLessEqual(internal, allowed, f"{mod} imports {internal - allowed}")

    def test_presentation_uses_only_the_service(self):
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertNotIn(True, [m.startswith("brokerage.") for m in mods if m], mods)
        names = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                 and n.module == "brokerage" for a in n.names}
        self.assertEqual(names, {"BrokerageService"})

    def test_no_matching_logic_in_the_page(self):
        js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"/[^/\n]+/\.test\(", js), "regex matching in the UI")
        for term in ("PERIODS", "CRED_STATUSES", ".bands", "sort(", "weight /"):
            self.assertNotIn(term, js)


class NFR6_Consistency(unittest.TestCase):
    def test_catalogue_order_does_not_matter(self):
        vol = interpret(CASE_A)
        base = [a.opportunity.id for a in broker(vol, CATALOGUE).ranked]
        for seed in range(5):
            shuffled = CATALOGUE[:]
            random.Random(seed).shuffle(shuffled)
            self.assertEqual([a.opportunity.id for a in broker(vol, shuffled).ranked], base)

    def test_no_scenario_specific_code(self):
        ids = set(SCENARIOS) | {"Case A", "Case B"}
        for path in PKG.glob("*.py"):
            src = path.read_text(encoding="utf-8")
            for i in ids:
                self.assertNotIn(f'"{i}"', src, f"{path.name} mentions scenario {i}")

    def test_case_b_is_only_an_input_change(self):
        s = Session(CATALOGUE)
        s.describe(CASE_A)
        step = s.describe(CASE_B)
        self.assertEqual(list(step.changes["fields_changed"]), ["online"])


class NFR7_Inspectability(unittest.TestCase):
    def test_every_question_has_an_answer(self):
        out = present(broker(interpret(CASE_A), CATALOGUE))
        self.assertTrue(out["interpretation"]["hard"])                       # what it understood
        self.assertTrue(out["trace"]["hard_checks"])                         # what it checked
        self.assertTrue(out["trace"]["candidates"])                          # what it found
        self.assertTrue(all(e["reason"] for e in out["excluded"]))           # why excluded
        self.assertTrue(all(r["coordinator"]["rank_reason"] for r in out["recommended"]))  # why higher
        self.assertTrue(out["trace"]["uncertainty"])                         # what is uncertain


class NFR8_Maintainability(unittest.TestCase):
    def test_new_opportunity_needs_no_code_change(self):
        raw = load_raw_catalogue()
        raw.append({"id": "tablet_tutor", "title": "Tablet tutor",
                    "record": {"involves": "Teach older adults individually to use a tablet",
                               "when_where": "Tue evening · online", "requirement": "None listed"}})
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "opps.json"
            p.write_text(json.dumps({"opportunities": raw}), encoding="utf-8")
            r = broker(interpret(CASE_A), JsonCatalogue(p).load())
        self.assertIn("tablet_tutor", [a.opportunity.id for a in r.recommended])

    def test_new_concept_needs_no_code_change(self):
        data = json.loads((ROOT / "data" / "concepts.json").read_text(encoding="utf-8"))
        data["concepts"]["gardening"] = {"label": "gardening", "phrases": ["garden", "allotment"]}
        cmap = ConceptMap(data)
        opp = parse_opportunity({"id": "g", "title": "Community allotment helper",
                                 "record": {"involves": "Help keep the community garden tidy",
                                            "when_where": "Sat daytime · 1 mile",
                                            "requirement": "None listed"}})
        vol = interpret("I love gardening. I'm free Saturday daytime, within 2 miles.", cmap=cmap)
        self.assertIn("gardening", vol.preferences)
        r = broker(vol, [opp], cmap=cmap)
        self.assertEqual([a.opportunity.id for a in r.recommended], ["g"])
        self.assertIn("gardening", cmap.labels())   # what the interface's meta would list

    def test_policy_is_data_and_validated(self):
        cfg = json.loads((ROOT / "data" / "ranking_policy.json").read_text(encoding="utf-8"))
        cfg["tie_breaks"].append("star_sign")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "policy.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_policy(p)


class NFR9_Extensibility(unittest.TestCase):
    def test_catalogue_source_is_replaceable(self):
        class InMemory:
            def load(self):
                return CATALOGUE[:2]
        self.assertEqual(len(BrokerageService(InMemory()).meta()["catalogue"]), 2)

    def test_retriever_is_replaceable(self):
        r = broker(interpret(CASE_A), CATALOGUE, retriever=AllowEverything())
        self.assertTrue(all(a.candidate for a in r.assessments))


class NFR10_Safety(unittest.TestCase):
    def _youth(self, statement):
        out = present(broker(interpret(statement), CATALOGUE))
        rec = next((r for r in out["recommended"] + out["also_viable"]
                    if r["id"] == "youth_reading_mentor"), None)
        return rec["coordinator"] if rec else None

    def test_unknown_eligibility_needs_confirmation(self):
        c = self._youth(CASE_A)
        self.assertEqual(c["eligibility"], "Needs confirmation")
        elig = [x for x in c["constraints_checked"] if x["check"] == "eligibility"]
        self.assertEqual(elig[0]["display"], "Needs confirmation")

    def test_a_claim_is_not_eligibility(self):
        c = self._youth("I'd like to help one to one. Weekday evenings, in person within 3 miles. "
                        "I have a DBS check.")
        self.assertEqual(c["eligibility"], "Needs confirmation")

    def test_the_coordinator_decides(self):
        out = present(broker(interpret(CASE_A), CATALOGUE))
        self.assertIn("coordinator decides", out["decision_note"])
        for r in out["recommended"]:
            self.assertIn("coordinator", r["coordinator"]["verdict"] + r["coordinator"]["decision_note"])


class NFR11_Performance(unittest.TestCase):
    def test_runs_feel_immediate(self):
        vol = interpret(CASE_A)
        t = time.perf_counter()
        for _ in range(20):
            broker(vol, CATALOGUE)
        self.assertLess((time.perf_counter() - t) / 20, 0.05)
        t = time.perf_counter()
        evaluate_all()
        self.assertLess(time.perf_counter() - t, 2.0)


class NFR12_Privacy(unittest.TestCase):
    def setUp(self):
        self.statement = CASE_A + " My name is Sam and I live at 4 Elm Road."
        self.session = Session(CATALOGUE)
        self.session.describe(self.statement)

    def test_coordinator_never_sees_the_raw_statement(self):
        payload = json.dumps(self.session.to_dict("coordinator"))
        for private in ("Sam", "Elm Road"):
            self.assertNotIn(private, payload)
        self.assertNotIn("baseline", payload)

    def test_volunteer_and_opportunity_data_are_separate(self):
        out = present(self.session.current.result, "coordinator")
        self.assertNotIn("statements", out["needs"])
        self.assertNotIn("not_understood", out["needs"])

    def test_panel_can_inspect_everything(self):
        self.assertIn("Elm Road", json.dumps(self.session.to_dict("panel")))


class NFR13_Usability(unittest.TestCase):
    def test_volunteer_level_has_no_internals(self):
        s = run_scenario(SCENARIOS["ranking_change"], CATALOGUE)
        payload = json.dumps(s.to_dict("volunteer"))
        # Identifiers that are not ordinary words ("reading" or "food" are both).
        internals = ({c for c in set(DEFAULT_MAP.concepts) | set(DEFAULT_MAP.mode_preferences)
                      if "_" in c}
                     | {o.id for o in CATALOGUE}
                     | {"score", "weight", "credential.", "max_distance", "needs_checking",
                        "strong_fit", "band", "fit_first", "confirmed_first"})
        for term in internals:
            self.assertNotIn(term, payload, term)

    def test_volunteer_level_is_ordinary_language(self):
        out = present(broker(interpret(CASE_A), CATALOGUE), "volunteer")
        self.assertIn("You are free on weekdays, in the evening.", out["understood"])
        self.assertTrue(any("assumed" in u for u in out["unsure"]))
        self.assertTrue(all(s["next_step"] for s in out["suggestions"]))

    def test_panel_level_has_the_reasoning(self):
        out = present(broker(interpret(CASE_A), CATALOGUE), "panel")
        self.assertIn("trace", out)


class NFR14_EvaluationReadiness(unittest.TestCase):
    REQUIRED = {"Case A", "Case B", "a changed constraint", "an unknown opportunity fact",
                "a semantic wording difference", "a failed hard constraint", "a ranking change"}

    def test_every_required_behaviour_has_a_scenario(self):
        self.assertLessEqual(self.REQUIRED, {s.get("demonstrates") for s in SCENARIOS.values()})

    def test_every_scenario_expectation_holds(self):
        report = evaluate_all()
        failed = [(s["id"], c) for s in report["scenarios"] for st in s["steps"]
                  for c in st["claims"] if not c["ok"]]
        self.assertEqual(failed, [])
        self.assertTrue(all(s["steps"] for s in report["scenarios"]))   # each states expectations


if __name__ == "__main__":
    unittest.main()
