"""The product brief's required behaviours, checked against the supplied cases and records.
Run with:  python -m unittest discover tests -v
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from brokerage import Session, broker, interpret, load_catalogue
from brokerage.cases import check_against_case, load_case, needs_from_case
from brokerage.domain import Opportunity, Attribute, RECORD
from brokerage.knowledge import find_concepts
from brokerage.ranking import TIE_BREAK_ORDER, rank
from brokerage.pipeline import evaluate
from brokerage.retrieval import ConceptRetriever
from brokerage.simulation import policy_alternative

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = load_catalogue()
A, B = load_case("A"), load_case("B")


def case_result(case, policy="confirmed_first"):
    return broker(needs_from_case(case), CATALOGUE, policy)


def rec_ids(r):
    return [x.evaluation.opportunity.id for x in r.recommendations]


class BriefSection8(unittest.TestCase):
    def test_different_wording_maps_to_the_same_concept(self):
        self.assertIn("one_to_one", find_concepts("Support adults individually"))
        self.assertIn("one_to_one", find_concepts("help people one to one"))
        self.assertIn("digital_support", find_concepts("Lead a group session on smartphone basics"))

    def test_online_as_a_mode_is_not_a_digital_skill(self):
        self.assertNotIn("digital_support", interpret("Online is fine.").preferences)

    def test_hard_constraints_come_before_fit_ranking(self):
        r = case_result(B)
        buddy = r.by_id("digital_access_buddy")
        self.assertEqual((buddy.relevance.level, buddy.feasibility.status), ("strong", "excluded"))
        self.assertIsNone(buddy.ranking)                    # strongest fit, never ranked

    def test_missing_distance_is_not_confirmed(self):
        e = case_result(A).by_id("form_filling_volunteer")
        dist = next(c for c in e.checks if c.name == "distance")
        self.assertEqual(dist.status, "unknown")
        self.assertEqual(e.feasibility.status, "needs_checking")
        self.assertNotIn("within", dist.detail)

    def test_unknown_safeguarding_is_not_treated_as_not_held(self):
        r = case_result(A)
        e = r.by_id("youth_reading_mentor")
        elig = next(c for c in e.checks if c.name == "eligibility")
        self.assertEqual(elig.status, "unknown")
        self.assertIn("does not mean they lack", elig.detail)
        self.assertNotEqual(e.feasibility.status, "excluded")
        brief = next(x.brief for x in r.recommendations + r.also_viable
                     if x.evaluation.opportunity.id == "youth_reading_mentor")
        self.assertEqual(brief.eligibility, "Needs confirmation")

    def test_one_to_one_vs_group_is_a_preference_conflict_not_an_exclusion(self):
        e = case_result(A).by_id("digital_skills_facilitator")
        self.assertEqual([c.found for c in e.conflicts], ["group"])
        self.assertEqual(e.feasibility.status, "confirmed")
        self.assertIn("digital_skills_facilitator", rec_ids(case_result(A)))

    def test_case_b_excludes_the_online_only_opportunity(self):
        e = case_result(B).by_id("digital_access_buddy")
        self.assertEqual(next(c for c in e.checks if c.name == "mode").status, "fail")
        self.assertNotIn("digital_access_buddy", rec_ids(case_result(B)))

    def test_changing_one_input_reruns_the_same_logic(self):
        s = Session(CATALOGUE)
        s.describe(A["statement"])
        by_control = s.correct("online", False)
        self.assertEqual(rec_ids(by_control.result), rec_ids(case_result(B)))
        self.assertEqual(list(by_control.changes["fields_changed"]), ["online"])

    def test_no_more_than_three(self):
        for case in (A, B):
            self.assertLessEqual(len(case_result(case).recommendations), 3)

    def test_reasons_trace_to_the_statement_and_the_record(self):
        r = broker(interpret(A["statement"]), CATALOGUE)
        for e in r.evaluations:
            record = " ".join(e.opportunity.record.values()).lower() + " " + e.opportunity.title.lower()
            for b in e.bridges.values():
                self.assertIn(b.listing_says.lower(), record, e.opportunity.id)
                self.assertIn(b.volunteer_said.lower(), A["statement"].lower(), e.opportunity.id)


class DecisionLogicFixes(unittest.TestCase):
    def test_every_opportunity_is_checked_and_every_exclusion_has_its_reason(self):
        r = case_result(A)
        self.assertTrue(all(e.checks for e in r.evaluations))
        cafe = r.by_id("community_cafe_host")
        self.assertEqual(cafe.feasibility.status, "excluded")
        self.assertIn("Tuesday daytime", cafe.failures[0].detail)
        packer = r.by_id("food_parcel_packer")
        self.assertEqual((packer.feasibility.status, packer.relevance.level), ("confirmed", "none"))
        self.assertIsNone(packer.ranking)

    def test_online_roles_get_no_distance_advantage(self):
        self.assertNotIn("distance", TIE_BREAK_ORDER)
        def opp(i, mode, dist):
            attrs = {"day": Attribute("Mon", RECORD), "period": Attribute("evening", RECORD),
                     "mode": Attribute(mode, RECORD), "distance_miles": Attribute(dist, RECORD),
                     "requirements": Attribute((), RECORD)}
            return Opportunity(i, i, {"involves": "Support adults individually", "when_where": "",
                                      "requirement": "None listed"}, attrs)
        cat = [opp("a_in_person", "in_person", 2.0), opp("b_online", "online", None)]
        needs = interpret("I'd like to help one to one. Weekday evenings, online or in person, "
                          "within 3 miles.")
        ranked = [e.opportunity.id for e in rank([evaluate(r, needs) for r in
                                                 ConceptRetriever().retrieve(cat, needs)],
                                                "confirmed_first")]
        self.assertEqual(ranked, ["a_in_person", "b_online"])   # alphabetical, not online-first

    def test_none_listed_is_not_proof_of_no_requirement(self):
        e = case_result(A).by_id("digital_access_buddy")
        elig = next(c for c in e.checks if c.name == "eligibility")
        self.assertEqual(elig.basis, "not_listed")
        self.assertIn("not proof", elig.detail)

    def test_coordinator_checks_are_split_by_who_answers(self):
        r = case_result(B)
        b = {x.evaluation.opportunity.id: x.brief for x in r.recommendations}
        self.assertEqual(b["form_filling_volunteer"].check_with_organisation,
                         ["Confirm the venue is within the volunteer's 3-mile limit."])
        self.assertEqual(b["form_filling_volunteer"].ask_the_volunteer, [])
        self.assertEqual(b["youth_reading_mentor"].check_with_organisation, [])
        self.assertIn("safeguarding clearance", b["youth_reading_mentor"].ask_the_volunteer[0])
        self.assertIn("flexible", b["digital_skills_facilitator"].ask_the_volunteer[0])

    def test_the_other_policy_is_shown_not_hidden(self):
        alt = policy_alternative(case_result(B))
        self.assertEqual(alt["current"]["order"][0], "Digital skills facilitator")
        self.assertEqual(alt["alternatives"]["fit_first"]["order"][0], "Form-filling volunteer")
        self.assertIn("not an objective truth", alt["note"])


class SuppliedCases(unittest.TestCase):
    def test_statement_and_case_file_agree_on_hard_requirements(self):
        s = Session(CATALOGUE)
        s.describe(A["statement"])
        a = check_against_case(s.needs)
        s.describe(B["statement"])
        b = check_against_case(s.needs)
        for chk in (a, b):
            hard = [d for d in chk["differences"] if "." not in d["field"]]
            self.assertEqual(hard, [], chk["case"])
            # the one known difference is reported, not hidden
            self.assertEqual([d["field"] for d in chk["differences"]], ["preference.digital_support"])

    def test_both_readings_give_the_same_recommendations(self):
        s = Session(CATALOGUE)
        a = s.describe(A["statement"])
        b = s.describe(B["statement"])
        self.assertEqual(rec_ids(a.result), rec_ids(case_result(A)))
        self.assertEqual(rec_ids(b.result), rec_ids(case_result(B)))

    def test_cli_runs_both_cases_through_the_engine(self):
        out = subprocess.run([sys.executable, str(ROOT / "run.py"), "--both"], capture_output=True,
                             text=True, check=True).stdout
        self.assertIn("WHAT CHANGED", out)
        self.assertIn("Digital access buddy dropped out", out)
        cli_src = (ROOT / "run.py").read_text(encoding="utf-8")
        self.assertNotRegex(cli_src, r"(?m)^\s*(from|import) broker\b(?!age)")   # the one engine

    def test_sample_output_reflects_the_implementation(self):
        live = subprocess.run([sys.executable, str(ROOT / "run.py"), "--both", "--compare", "--trace"],
                              capture_output=True, text=True, check=True).stdout
        saved = (ROOT / "sample_output" / "both_cases.txt").read_text(encoding="utf-8")
        self.assertEqual(saved, live, "regenerate: python run.py --both --compare --trace > sample_output/both_cases.txt")


if __name__ == "__main__":
    unittest.main()
