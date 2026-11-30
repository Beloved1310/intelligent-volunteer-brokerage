"""What the listing data can support (the brief's "What can the data actually support?").
Records can be incomplete or inconsistent, and organisational details are not for everyone.
Run with:
    python -m unittest discover tests -v
"""
import json
import unittest

from brokerage import BrokerageService, interpret
from brokerage.catalogue import parse_opportunity
from brokerage.vocabulary import FAIL, PASS, UNKNOWN
from brokerage.feasibility import check_availability, check_distance, check_mode
from fixtures import CASE_A, CASE_B


def listing(when_where, involves="Help people get online, one to one."):
    return parse_opportunity({"id": "x", "title": "Test role",
                              "record": {"involves": involves, "when_where": when_where}})


EVENINGS_IN_PERSON = interpret("I can volunteer on Wednesday evenings, in person, up to three miles.")
EVENINGS_ONLINE = interpret("I can volunteer on Wednesday and Thursday evenings, online only. "
                            "I can't volunteer in person.")


class ARecordThatContradictsItselfIsUnknown(unittest.TestCase):
    """Decision 03 for listings: when a record says two things that cannot both hold, neither wins."""

    def test_online_and_in_person(self):
        o = listing("Wednesday evening · online · in person")
        self.assertIsNone(o.mode)
        self.assertTrue(o.attr("mode").conflict)
        c = check_mode(o, EVENINGS_IN_PERSON)
        self.assertEqual(c.status, UNKNOWN)
        self.assertIn('"online"', c.detail.lower())
        self.assertIn('"in person"', c.detail.lower())
        self.assertIn("contradicts itself", c.detail)
        self.assertIn("online or in person", c.action)

    def test_online_with_a_distance(self):
        o = listing("Wednesday evening · online · 2 miles")
        self.assertTrue(o.attr("mode").conflict)
        self.assertEqual(o.distance_miles, 2.0)          # kept, in case it is in person
        self.assertEqual(check_mode(o, EVENINGS_IN_PERSON).status, UNKNOWN)

    def test_a_clear_record_is_not_a_conflict(self):
        for ww in ("Wednesday evening · online", "Wednesday evening · in person, 1 mile",
                   "Wednesday evening · 1 mile"):
            self.assertFalse(listing(ww).attr("mode").conflict, ww)

    def test_the_sample_records_have_no_contradictions(self):
        for o in BrokerageService().catalogue:
            self.assertFalse(o.attr("mode").conflict, o.title)


class OnlineOrInPersonIsAChoice(unittest.TestCase):
    """"Online or in person" offers both: one the volunteer can do is enough."""
    o = listing("Wednesday evening · online or in person")

    def test_either_mode_the_volunteer_can_do_passes(self):
        self.assertEqual(check_mode(self.o, EVENINGS_IN_PERSON).status, PASS)
        self.assertEqual(check_mode(self.o, EVENINGS_ONLINE).status, PASS)
        self.assertFalse(self.o.attr("mode").conflict)

    def test_distance_does_not_apply_to_someone_who_can_do_it_online(self):
        self.assertEqual(check_distance(self.o, EVENINGS_ONLINE).status, PASS)

    def test_neither_mode_fails(self):
        vol = interpret("I can volunteer on Wednesday evenings. I can't volunteer online. I can't volunteer in person.")
        self.assertEqual(check_mode(self.o, vol).status, FAIL)


class EveryListedDayIsKept(unittest.TestCase):
    """A record with several days keeps them all. It is never cut to the first one."""
    o = listing("Wednesday and Thursday evenings · in person, 1 mile")

    def test_all_days_are_read(self):
        self.assertEqual(self.o.days, ("Wed", "Thu"))
        self.assertIsNone(self.o.day)
        self.assertEqual(self.o.schedule, "Wednesday and Thursday evening")

    def test_free_on_every_day_passes(self):
        self.assertEqual(check_availability(self.o, EVENINGS_ONLINE).status, PASS)

    def test_free_on_some_days_asks_the_organisation(self):
        c = check_availability(self.o, EVENINGS_IN_PERSON)
        self.assertEqual(c.status, UNKNOWN)
        self.assertIn("Wednesday", c.action)
        self.assertIn("organisation", c.action)

    def test_free_on_none_fails(self):
        vol = interpret("I can volunteer on Friday evenings.")
        self.assertEqual(check_availability(self.o, vol).status, FAIL)


class RestrictedDetailsReachCoordinatorsOnly(unittest.TestCase):
    """Organisational details sit apart from the record: no rule reads them, and only the
    coordinator's payload carries them (decision 08)."""

    @classmethod
    def setUpClass(cls):
        cls.service = BrokerageService()
        steps = [{"action": "describe", "statement": t} for t in (CASE_A, CASE_B)]
        cls.views = cls.service.handle_run({"steps": steps, "audiences": ["volunteer", "coordinator", "panel"]})
        cls.secrets = [v for o in cls.service.catalogue for v in o.restricted.values()]

    def test_there_is_an_example_to_protect(self):
        self.assertTrue(self.secrets)

    def test_the_coordinator_sees_them(self):
        restricted = self.views["coordinator"]["steps"][-1]["output"]["restricted"]
        self.assertEqual(sorted(v for d in restricted.values() for v in d.values()), sorted(self.secrets))

    def test_no_one_else_does(self):
        elsewhere = {"volunteer": self.views["volunteer"], "panel": self.views["panel"], "meta": self.service.meta()}
        for name, payload in elsewhere.items():
            text = json.dumps(payload)
            for secret in self.secrets:
                self.assertNotIn(secret, text, f"{name} carries a restricted detail")

    def test_no_rule_reads_them(self):
        for o in self.service.catalogue:
            for key in o.restricted:
                self.assertNotIn(key, o.record)
                self.assertNotIn(key, o.attributes)


if __name__ == "__main__":
    unittest.main()
