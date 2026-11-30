"""The demonstration page's words (data/demo_guide.json) and its live examples. Run with:
    python -m unittest discover tests -v
"""
import json
import re
import unittest
from pathlib import Path

from brokerage import BrokerageService, Session, load_catalogue
from brokerage.cases import load_case

ROOT = Path(__file__).resolve().parent.parent
GUIDE = BrokerageService.guide()
CATALOGUE = load_catalogue()
TITLES = [o.title for o in CATALOGUE]


# The framing the brief requires (decision 07), shared with frontend/scripts/browser-check.mjs.
# Exact phrases on purpose: a change to data/required_framing.json is a decision, not a copy edit.
REQUIRED_FRAMING = {k: v for k, v in json.loads(
    (ROOT / "data" / "required_framing.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}


def framing_problems(idea):
    return [f"{field}: missing {phrase!r}" for field, phrases in REQUIRED_FRAMING.items()
            for phrase in phrases if phrase not in idea.get(field, "")]


DECISIONS = ROOT / "docs" / "decisions"


def core_decision_numbers():
    """The two-digit numbers of the core decision files: '08' for 08-audience-payloads.md."""
    return {path.name[:2] for path in DECISIONS.glob("[0-9][0-9]-*.md")}


class Guide(unittest.TestCase):
    def test_follows_the_brief_sequence(self):
        """The brief's eight sections are all still here, in its order. Since decision 08 they sit
        under one heading per audience: the dashboard (why it exists), the volunteer's journey
        (numbered), coordinators, and behind the scenes (which ends on the limits)."""
        self.assertEqual([s["id"] for s in GUIDE["sections"]],
                         ["idea", "input", "understood", "checked", "recommendations", "change",
                          "limits", "coordinator"])
        journey = [s for s in GUIDE["sections"] if "number" in s]
        self.assertEqual([s["id"] for s in journey], ["input", "understood", "checked", "recommendations", "change"])
        self.assertEqual([s["number"] for s in journey], list(range(1, 6)))
        headings = {s["id"]: s.get("heading") for s in GUIDE["sections"] if "number" not in s}
        self.assertEqual(headings, {"idea": "Dashboard", "limits": "Behind the scenes",
                                    "coordinator": "For coordinators"})

    def test_the_idea_is_framed_honestly(self):
        self.assertEqual(framing_problems(GUIDE["idea"]), [])

    def test_the_home_page_shows_every_required_field(self):
        """The words must reach the page, not only the data file. The browser check confirms they are visible."""
        home = (ROOT / "frontend" / "src" / "app" / "page.tsx").read_text(encoding="utf-8")
        self.assertTrue(re.search(r"<IdeaView\s*/>", home), "the home page no longer shows the idea")
        view = (ROOT / "frontend" / "src" / "features" / "idea" / "IdeaView.tsx").read_text(encoding="utf-8")
        for field in REQUIRED_FRAMING:
            self.assertTrue(re.search(r"\{\s*idea\." + field + r"\s*\}", view),
                            f"IdeaView no longer renders idea.{field}")

    def test_weaker_framing_is_caught(self):
        """Each of these was once proposed or shipped. Every one must fail."""
        weaker = {
            "caveat without the 'not every volunteer' claim":
                {"caveat": "This is one person's experience. The roles and volunteer cases come from the "
                            "KTP exercise brief."},
            "caveat that drops where the cases came from":
                {"caveat": "This is one person's experience, not a claim that every volunteer feels the same."},
            "caveat that calls it a KTP brief, not an exercise":
                {"caveat": "This is one person's experience, not a claim that every volunteer feels the same. "
                           "The roles and volunteer cases come from the KTP brief."},
            "principle without the relevance contrast":
                {"principle": "Recommend roles that fit and are practical. Show what still needs checking."},
            "principle that no longer says what is uncertain":
                {"principle": "Don't just recommend what sounds relevant. Recommend what is worth pursuing."},
            "personal story with its origin removed":
                {"personal": "I wanted to use my technology and teaching skills as a volunteer."},
        }
        for name, change in weaker.items():
            self.assertTrue(framing_problems({**GUIDE["idea"], **change}), f"not caught: {name}")

    def test_design_decisions_cite_core_decisions(self):
        """Every decision the demonstration cites is a core decision file."""
        core = core_decision_numbers()
        for d in GUIDE["design_decisions"]:
            self.assertTrue(d["refs"], f"{d['id']} cites no core decision")
            for ref in d["refs"]:
                self.assertIn(ref, core, f"{d['id']} cites {ref}, which is not a core decision")

    def test_core_decisions_are_indexed(self):
        index = (DECISIONS / "README.md").read_text(encoding="utf-8")
        core = sorted(DECISIONS.glob("[0-9][0-9]-*.md"))
        self.assertTrue(core, "no core decision files")
        for path in core:
            self.assertIn(f"]({path.name})", index, f"{path.name} is not in the index")
        self.assertFalse((DECISIONS / "history.md").exists(), "the entry-by-entry log was retired")

    def test_every_decision_number_in_the_code_leads_somewhere(self):
        """A 'decision 08' in a comment, test or data file must name a core file, so it never dangles.
        The old D-n log numbers led to a log that no longer exists, so none may come back."""
        core = core_decision_numbers()
        skip = {"node_modules", ".next", ".next-dev", "out", ".git"}
        for path in ROOT.rglob("*"):
            if path.suffix not in {".py", ".ts", ".tsx", ".mjs", ".json", ".md", ".css", ".sh"}:
                continue
            if skip & set(path.relative_to(ROOT).parts) or not path.is_file() or path == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            where = path.relative_to(ROOT)
            self.assertNotRegex(text, r"\bD-\d+\b", f"{where} cites an old decision-log number")
            for cited in re.findall(r"\bdecisions? (\d\d(?: and \d\d)*)", text):
                for ref in re.findall(r"\d\d", cited):
                    self.assertIn(ref, core, f"{where} cites decision {ref}, which is not a core decision")

    def test_the_brief_s_data_ideas_are_addressed(self):
        """The brief raises a knowledge graph and open data (ODI). The demo's Limits page names both,
        and core decision 12 says how the model maps onto each, including the gaps."""
        limits = " ".join(l["detail"] + " " + l["next"] for l in GUIDE["limitations"])
        self.assertIn("knowledge graph", limits)
        self.assertIn("open data", limits)
        self.assertIn("ODI volunteering data standard", limits)
        decision = (DECISIONS / "12-data-and-deployment.md").read_text(encoding="utf-8")
        for needed in ("## Knowledge graph and open data", "SKOS", "PROV-O", "volunteeringdata.io",
                       "allowsRemoteParticipation", "DBSCheck", "never part of an open feed"):
            self.assertIn(needed, decision)

    def test_every_limit_sits_in_exactly_one_theme(self):
        """The Limits page groups the limits into themes. None may be lost or shown twice."""
        placed = [i for theme in GUIDE["limit_themes"] for i in theme["limits"]]
        self.assertEqual(sorted(placed), sorted(l["id"] for l in GUIDE["limitations"]))
        self.assertEqual(len(placed), len(set(placed)))
        for theme in GUIDE["limit_themes"]:
            self.assertTrue(theme["title"] and theme["summary"].endswith("."), theme["title"])
            self.assertIn(theme.get("shows", "research_before_pilot"), ("rephrasing", "research_before_pilot"))

    def test_limitations_are_all_there_and_measured(self):
        ids = {l["id"] for l in GUIDE["limitations"]}
        for required in ("fictional_dataset", "small_vocabulary", "manual_policy",
                         "incomplete_information", "no_integration", "no_effectiveness"):
            self.assertIn(required, ids)
        facts = BrokerageService().catalogue_facts()
        for l in GUIDE["limitations"]:
            for key in re.findall(r"\{(\w+)\}", l["fact"]):
                self.assertIn(key, facts, l["id"])
        self.assertTrue(GUIDE["research_before_pilot"])

    def test_words_never_state_a_result(self):
        """Specific results come from the live run, so no caption names an opportunity."""
        texts = [s.get("caption", "") for s in GUIDE["sections"]] + list(GUIDE["idea"].values()) + \
                [GUIDE["summary"], GUIDE["understanding_limits"], GUIDE["policy_tradeoff"]] + \
                list(GUIDE["rephrasing"].values()) + \
                [d["rule"] for d in GUIDE["design_decisions"]]
        for t in texts:
            for title in TITLES:
                self.assertNotIn(title, t)


class SameNeedsOtherWords(unittest.TestCase):
    """Case A reworded (data/case_a.json → rephrased) shows how far the rules reach and where they
    stop (decision 01). The comparison is computed, so these check its shape, not fixed numbers."""

    @classmethod
    def setUpClass(cls):
        cls.view = BrokerageService().meta()["rephrasing"]
        cls.verdicts = {k: {r["field"]: r[k]["verdict"] for r in cls.view["rows"]}
                        for k in ("original", "rephrased")}

    def test_it_is_case_a_in_other_words(self):
        case = load_case("A")
        w = self.view["wordings"]
        self.assertEqual(w["original"]["statement"], case["statement"])
        self.assertEqual(w["rephrased"]["statement"], case["rephrased"])
        self.assertNotEqual(case["statement"], case["rephrased"])

    def test_case_a_own_words_are_read_in_full(self):
        self.assertEqual(set(self.verdicts["original"].values()), {"understood"})
        self.assertEqual(self.view["wordings"]["original"]["not_understood"], [])

    def test_the_other_words_show_reach_and_a_limit(self):
        """It must handle some of the rewording, and still show where the rules stop."""
        verdicts = set(self.verdicts["rephrased"].values())
        self.assertIn("understood", verdicts)
        self.assertTrue(verdicts & {"missed", "misread"})

    def test_unknown_wording_is_listed_not_guessed(self):
        statement = self.view["wordings"]["rephrased"]["statement"]
        for sentence in self.view["wordings"]["rephrased"]["not_understood"]:
            self.assertIn(sentence, statement)
        for row in self.view["rows"]:
            r = row["rephrased"]
            if r["verdict"] == "missed":   # not heard at all, or heard in words the checks can't use
                self.assertTrue(r["quote"] == "" and r["text"] == "not heard" or r["quote"] in statement)

    def test_a_missed_fact_is_never_a_pass(self):
        """The travel time is not turned into miles, so no in-person role is confirmed (decision 01)."""
        self.assertEqual(self.verdicts["rephrased"]["max_distance_miles"], "missed")
        mode = {o.title: o.mode for o in load_catalogue()}
        for r in self.view["wordings"]["rephrased"]["outcome"]["recommended"]:
            if mode[r["title"]] != "online":
                self.assertNotEqual(r["status"], "CONFIRMED", r["title"])

    def test_counts_add_up(self):
        for k, counts in self.view["counts"].items():
            self.assertEqual(sum(counts.values()), len(self.view["rows"]), k)


class LiveExamples(unittest.TestCase):
    def setUp(self):
        s = Session(CATALOGUE)
        self.out = s.describe(load_case("A")["statement"]).to_dict("panel")["output"]

    def test_one_live_example_set_per_decision(self):
        self.assertEqual(set(self.out["design_examples"]), {d["id"] for d in GUIDE["design_decisions"]})

    def test_examples_come_from_this_run(self):
        ex = self.out["design_examples"]
        self.assertTrue(any("Form-filling volunteer" in x and "needs confirmation" in x
                            for x in ex["relevance_vs_feasibility"]))
        self.assertTrue(any("inferred from \"three miles\"" in x for x in ex["evidence_vs_inference"]))

    def test_facts_are_computed_not_written(self):
        class Two:
            def load(self):
                return CATALOGUE[:2]
        self.assertEqual(BrokerageService(Two()).catalogue_facts()["opportunities"], 2)

    def test_meta_serves_both_supplied_cases_verbatim(self):
        meta = BrokerageService().meta()
        self.assertEqual(meta["cases"]["A"]["statement"], load_case("A")["statement"])
        self.assertEqual(meta["cases"]["B"]["statement"], load_case("B")["statement"])


if __name__ == "__main__":
    unittest.main()
