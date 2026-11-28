"""Behaviour tests. Run with:  python -m unittest discover tests"""
import copy
import json
import unittest
from pathlib import Path

from broker.concepts import find_concepts
from broker.rank import evaluate, shortlist

DATA = Path(__file__).resolve().parent.parent / "data"
OPPS = json.loads((DATA / "opportunities.json").read_text(encoding="utf-8"))["opportunities"]
CASE_A = json.loads((DATA / "case_a.json").read_text(encoding="utf-8"))
CASE_B = json.loads((DATA / "case_b.json").read_text(encoding="utf-8"))
BY_ID = {o["id"]: o for o in OPPS}


def titles(res, key="recommended"):
    return [e.opp["id"] for e in res[key]]


class Wording(unittest.TestCase):
    def test_different_words_same_concept(self):
        self.assertIn("one_to_one", find_concepts("Help people individually"))
        self.assertIn("one_to_one", find_concepts("one-to-one support"))
        self.assertIn("digital_support", find_concepts("Lead a session on smartphone basics"))

    def test_delivery_mode_is_not_an_activity(self):
        # "Online is fine" describes how, not what; it must not count as digital support.
        self.assertNotIn("digital_support", find_concepts("Online is fine"))


class HardConstraints(unittest.TestCase):
    def test_case_a_top_result(self):
        self.assertEqual(titles(shortlist(CASE_A, OPPS))[0], "digital_access_buddy")

    def test_case_b_never_returns_online(self):
        for e in shortlist(CASE_B, OPPS)["recommended"]:
            self.assertNotEqual(e.opp["structured"]["mode"], "online")

    def test_at_most_three(self):
        self.assertLessEqual(len(shortlist(CASE_A, OPPS)["recommended"]), 3)

    def test_unknown_clearance_is_never_confirmed(self):
        for case in (CASE_A, CASE_B):
            ev = evaluate(BY_ID["youth_reading_mentor"], case)
            self.assertEqual(ev.feasibility, "unconfirmed")

    def test_verified_clearance_confirms_role(self):
        vol = copy.deepcopy(CASE_B)
        vol["credentials"]["safeguarding_clearance"] = "verified"
        self.assertEqual(evaluate(BY_ID["youth_reading_mentor"], vol).feasibility, "confirmed")

    def test_missing_distance_is_not_assumed(self):
        ev = evaluate(BY_ID["form_filling_volunteer"], CASE_A)
        self.assertEqual(ev.feasibility, "unconfirmed")

    def test_distance_limit_responds(self):
        vol = copy.deepcopy(CASE_A)
        self.assertEqual(evaluate(BY_ID["conversation_partner"], vol).feasibility, "excluded")
        vol["requirements"]["max_distance_miles"] = 5
        self.assertEqual(evaluate(BY_ID["conversation_partner"], vol).feasibility, "confirmed")

    def test_returns_none_when_nothing_fits(self):
        vol = copy.deepcopy(CASE_A)
        vol["requirements"]["periods"] = ["morning"]
        self.assertEqual(shortlist(vol, OPPS)["recommended"], [])


class Ranking(unittest.TestCase):
    def test_no_preference_met_is_not_recommended(self):
        self.assertNotIn("food_parcel_packer", titles(shortlist(CASE_A, OPPS)))

    def test_group_conflict_is_reported(self):
        ev = evaluate(BY_ID["digital_skills_facilitator"], CASE_A)
        self.assertTrue(ev.conflicts)

    def test_policy_changes_order(self):
        default = titles(shortlist(CASE_B, OPPS))
        fit_first = titles(shortlist(CASE_B, OPPS, policy="fit_first"))
        self.assertEqual(default[0], "digital_skills_facilitator")
        self.assertEqual(fit_first[0], "form_filling_volunteer")


if __name__ == "__main__":
    unittest.main()
