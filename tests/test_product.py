"""The product brief's required behaviours, checked against the supplied cases and records.
Run with:  python -m unittest discover tests -v
"""
import unittest

from brokerage import BrokerageService, Session, broker, interpret, load_catalogue
from brokerage.cases import check_against_case, load_case
from brokerage.domain import Attribute, Opportunity
from brokerage.vocabulary import RECORD
from brokerage.concepts import find_concepts
from brokerage.ranking import TIE_BREAK_ORDER, rank
from brokerage.pipeline import evaluate
from brokerage.retrieval import ConceptRetriever
from brokerage.simulation import policy_alternative
from fixtures import READING_UNSURE

CATALOGUE = load_catalogue()
A, B = load_case("A"), load_case("B")


def case_result(case, policy="confirmed_first"):
    """The supplied case, run as the web application runs it: Case A is described, and
    Case B is applied as a change on top of it."""
    s = Session(CATALOGUE, policy)
    s.describe(A["statement"])
    if case is B:
        s.describe(B["statement"])
    return s.current.result


def rec_ids(r):
    return [x.evaluation.opportunity.id for x in r.recommendations]


class BriefSection8(unittest.TestCase):
    def test_each_match_names_which_of_the_three_kinds_it_is(self):
        """The brief: distinguish a strong fit, a weaker but viable option and an unconfirmed role.
        Case A has one of each, and the volunteer's card says which in the brief's own words."""
        steps = [{"action": "describe", "statement": A["statement"]}]
        out = BrokerageService().handle_run({"steps": steps, "audiences": ["volunteer"]})
        recs = out["volunteer"]["steps"][0]["output"]["recommendations"]
        kinds = {r["title"]: r["kind"] for r in recs}
        self.assertEqual([k.split(":")[0] for k in kinds.values()],
                         ["A strong fit", "A weaker but viable option", "An unconfirmed role"])
        self.assertIn("one to one", kinds["Digital skills facilitator"])     # what makes it weaker
        self.assertIn("distance", kinds["Form-filling volunteer"])           # what is still unconfirmed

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
        # Shown to the coordinator as "Needs confirmation" when the volunteer asks for the role's work.
        r2 = broker(interpret(READING_UNSURE), CATALOGUE)
        brief = next(x.brief for x in r2.recommendations + r2.also_viable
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
        self.assertIn("flexible", b["digital_skills_facilitator"].ask_the_volunteer[0])
        self.assertNotIn("youth_reading_mentor", b)   # matches only "one to one": not recommended
        # A clearance question goes to the volunteer, not the organisation.
        r2 = broker(interpret(READING_UNSURE), CATALOGUE)
        youth = next(x.brief for x in r2.recommendations if x.evaluation.opportunity.id == "youth_reading_mentor")
        self.assertEqual(youth.check_with_organisation, [])
        self.assertIn("safeguarding clearance", youth.ask_the_volunteer[0])

    def test_cant_do_group_work_rules_out_the_group_role(self):
        """A volunteer's "no" is respected end to end: once read as a wish, now a failed check."""
        s = Session(CATALOGUE)
        s.describe(A["statement"])
        result = s.describe("I can't do group work.").result
        e = result.by_id("digital_skills_facilitator")
        self.assertEqual(next(c.status for c in e.checks if c.name == "exclusions"), "fail")
        self.assertNotIn("Digital skills facilitator",
                         [r.evaluation.opportunity.title for r in result.recommendations])

    def test_the_other_policy_is_shown_not_hidden(self):
        alt = policy_alternative(case_result(B))
        self.assertEqual(alt["current"]["order"][0], "Digital skills facilitator")
        self.assertEqual(alt["alternatives"]["fit_first"]["order"][0], "Form-filling volunteer")
        self.assertIn("not an objective truth", alt["note"])
        self.assertNotIn("disagree", alt["note"])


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


if __name__ == "__main__":
    unittest.main()
