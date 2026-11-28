"""Behaviour tests for the brokerage simulation build. Run with:
    python -m unittest discover tests -v
"""
import json
import unittest
from pathlib import Path

from brokerage import Session, broker, interpret, load_catalogue, present, run_scenario
from brokerage.model import (EXCLUDED, INFERRED, NOT_RELEVANT, STRONG, UNCONFIRMED, UNKNOWN,
                             VIABLE)

DATA = Path(__file__).resolve().parent.parent / "data"
CATALOGUE = load_catalogue(DATA / "opportunities.json")
SCENARIOS = {s["id"]: s for s in json.loads((DATA / "scenarios.json").read_text())["scenarios"]}
CASE_A = ("I'd like to help people one to one, ideally using the digital support skills I already "
          "have. I can only volunteer on weekday evenings. Online is fine, but I can't travel more "
          "than three miles. I don't know if my safeguarding clearance is valid for a new role.")
CASE_B_UPDATE = "I can no longer volunteer online. Everything else stays the same."


def rec_ids(result):
    return [a.opportunity.id for a in result.recommended]


class Interpretation(unittest.TestCase):
    def setUp(self):
        self.p = interpret(CASE_A)

    def test_hard_constraints_read_from_words(self):
        self.assertEqual(self.p.fact("days").value, ("Mon", "Tue", "Wed", "Thu", "Fri"))
        self.assertEqual(self.p.fact("periods").value, ("evening",))
        self.assertEqual(self.p.fact("max_distance_miles").value, 3)
        self.assertIs(self.p.fact("online").value, True)

    def test_inference_is_labelled_not_hidden(self):
        f = self.p.fact("in_person")
        self.assertIs(f.value, True)
        self.assertEqual(f.source, INFERRED)

    def test_uncertain_credential_stays_unknown(self):
        self.assertEqual(self.p.credential("safeguarding_clearance").value, "unknown")

    def test_preferences_and_hedge(self):
        self.assertEqual(self.p.preferences["one_to_one"].weight, 1.0)
        self.assertEqual(self.p.preferences["digital_support"].weight, 0.5)  # "ideally"

    def test_delivery_mode_is_not_an_activity(self):
        self.assertNotIn("digital_support", interpret("Online is fine.").preferences)

    def test_every_value_has_evidence(self):
        for f in self.p.facts.values():
            self.assertTrue(f.evidence)
        for pref in self.p.preferences.values():
            self.assertTrue(pref.evidence[0].quote)

    def test_nothing_invented_from_silence(self):
        p = interpret("I'd love to help with reading.")
        for name in ("days", "periods", "online", "in_person", "max_distance_miles"):
            self.assertIsNone(p.fact(name).value, name)

    def test_unused_words_are_reported(self):
        self.assertEqual(interpret("My cat is called Biscuit.").unused, ["My cat is called Biscuit."])

    def test_update_carries_over_and_overrides(self):
        p = interpret(CASE_B_UPDATE, prior=self.p)
        self.assertIs(p.fact("online").value, False)
        self.assertTrue(p.fact("days").carried)
        self.assertEqual(p.fact("max_distance_miles").value, 3)
        self.assertEqual(p.unused, [])

    def test_additive_availability(self):
        p = interpret("Actually I can do Thursday evenings too.",
                      prior=interpret("I'm free on Saturday mornings."))
        self.assertEqual(p.fact("days").value, ("Thu", "Sat"))

    def test_claimed_credential_is_not_verified(self):
        self.assertEqual(interpret("I have a DBS check.").credential("safeguarding_clearance").value,
                         "claimed")


class Brokerage(unittest.TestCase):
    def test_case_a(self):
        r = broker(interpret(CASE_A), CATALOGUE)
        self.assertEqual(rec_ids(r)[0], "digital_access_buddy")
        self.assertEqual(r.by_id("digital_access_buddy").category, STRONG)
        self.assertLessEqual(len(r.recommended), 3)

    def test_four_categories_are_distinguished(self):
        r = broker(interpret(CASE_A), CATALOGUE)
        self.assertEqual(r.by_id("digital_skills_facilitator").category, VIABLE)
        self.assertEqual(r.by_id("form_filling_volunteer").category, UNCONFIRMED)
        self.assertEqual(r.by_id("conversation_partner").category, EXCLUDED)
        self.assertEqual(r.by_id("food_parcel_packer").category, NOT_RELEVANT)

    def test_terminology_bridge(self):
        a = broker(interpret(CASE_A), CATALOGUE).by_id("form_filling_volunteer")
        self.assertEqual(a.bridges["one_to_one"].volunteer_said, "one to one")
        self.assertEqual(a.bridges["one_to_one"].listing_says, "individually")

    def test_missing_distance_is_unknown_not_pass(self):
        a = broker(interpret(CASE_A), CATALOGUE).by_id("form_filling_volunteer")
        self.assertEqual(next(c for c in a.checks if c.name == "distance").status, UNKNOWN)

    def test_no_travel_limit_means_unknown(self):
        a = broker(interpret("I like reading. I can do in person on Thursday evenings."),
                   CATALOGUE).by_id("youth_reading_mentor")
        self.assertEqual(next(c for c in a.checks if c.name == "distance").status, UNKNOWN)

    def test_ruled_out_activity_excludes(self):
        r = broker(interpret("Something digital, but I don't want to work with children. "
                             "Weekday evenings, in person, up to 3 miles."), CATALOGUE)
        self.assertEqual(r.by_id("youth_reading_mentor").category, EXCLUDED)

    def test_conflict_reported(self):
        a = broker(interpret(CASE_A), CATALOGUE).by_id("digital_skills_facilitator")
        self.assertEqual(a.conflicts[0].found, "group")

    def test_nothing_fits_returns_none(self):
        r = broker(interpret("I want to help with digital things on Sunday mornings."), CATALOGUE)
        self.assertEqual(r.recommended, [])

    def test_output_is_json_serialisable(self):
        json.dumps(present(broker(interpret(CASE_A), CATALOGUE)))


class Simulation(unittest.TestCase):
    def test_change_of_circumstances_reruns_and_explains(self):
        s = Session(CATALOGUE)
        s.describe(CASE_A)
        step = s.describe(CASE_B_UPDATE)
        self.assertIn("digital_access_buddy", step.changes["recommendations"]["left"])
        moved = next(r for r in step.changes["roles"] if r["id"] == "digital_access_buddy")
        self.assertEqual(moved["caused_by"], ["online"])
        for a in step.result.recommended:
            self.assertNotEqual(a.opportunity.mode, "online")

    def test_verification_resolves_unknown(self):
        s = run_scenario(SCENARIOS["case_a_to_b"])
        verify = s.steps[2]
        self.assertEqual(verify.result.by_id("youth_reading_mentor").category, VIABLE)
        moved = next(r for r in verify.changes["roles"] if r["id"] == "youth_reading_mentor")
        self.assertEqual(moved["caused_by"], ["credential.safeguarding_clearance"])

    def test_policy_trade_off(self):
        s = Session(CATALOGUE)
        s.describe(CASE_A)
        s.describe(CASE_B_UPDATE)
        self.assertEqual(rec_ids(s.current.result)[0], "digital_skills_facilitator")
        self.assertEqual(rec_ids(s.set_policy("fit_first").result)[0], "form_filling_volunteer")

    def test_session_serialises(self):
        json.dumps(run_scenario(SCENARIOS["case_a_to_b"]).to_dict())


if __name__ == "__main__":
    unittest.main()
