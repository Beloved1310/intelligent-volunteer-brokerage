"""The evaluation panel (data/evaluation_tests.json). These tests check the panel itself:
that it runs, that it can fail, and that it never claims more than it shows. Run with:
    python -m unittest discover tests -v
"""
import copy
import unittest

from brokerage import BrokerageService, broker, interpret, load_catalogue, present
from brokerage.claims import check_step
from brokerage.evaluation import load_evaluation_tests, run_test, run_tests
from brokerage.simulation import run_scenario

SPEC = load_evaluation_tests()
TESTS = {t["id"]: t for t in SPEC["tests"]}
FIELDS = ("input", "expected", "actual", "result", "reason", "known_limitation",
          "potential_false_positive", "potential_false_negative", "next_research_question")


class ReadableChecks(unittest.TestCase):
    """The page shows each test as one sentence and a list of checks in plain words."""

    @classmethod
    def setUpClass(cls):
        cls.report = run_tests()
        cls.ids = {o.id for o in load_catalogue()} | {"tech_drop_in"}

    def test_each_test_says_what_it_checks_in_one_sentence(self):
        for t in self.report["tests"]:
            self.assertTrue(t["checks"].endswith("."), t["title"])
            self.assertEqual(t["checks"].count(". "), 0, t["title"])

    def test_checks_name_roles_and_states_not_codes(self):
        codes = list(self.ids) + ["relevant_but_", "feasible_but_", "needs_checking", "-> "]
        for t in self.report["tests"]:
            for c in t["checked"]:
                for code in codes:
                    self.assertNotIn(code, c["text"], t["title"])

    def test_merging_never_hides_a_claim(self):
        """Every claim is in some line, and a line holds only if all its claims held."""
        test = copy.deepcopy(TESTS["evidence_integrity"])
        # One more "never says" claim, which fails: the listing does say this.
        test["steps"][-1]["expect"]["text_excludes"]["tech_drop_in"].append("does not record the distance")
        r = run_test(test)
        never = [c for c in r["checked"] if "never says" in c["text"]]
        self.assertEqual(len(never), 1)                       # nine claims, one line
        self.assertIn('"Monday"', never[0]["text"])
        self.assertIn('"does not record the distance"', never[0]["text"])
        self.assertFalse(never[0]["ok"])                      # the failing claim is not hidden by the merge
        self.assertEqual(r["result"], "FAIL")


class StructuredOutput(unittest.TestCase):
    """The full output the page lays out is the same run as the text trace, as fields."""

    @classmethod
    def setUpClass(cls):
        cls.by = {t["id"]: t for t in run_tests()["tests"]}

    def test_a_role_carries_its_links_checks_and_placing(self):
        role = self.by["semantic_wording"]["output"]["roles"][0]
        self.assertEqual(role["title"], "Digital access buddy")
        self.assertIn({"said": "technology", "listing": "get online", "meaning": "digital support"}, role["links"])
        self.assertEqual({c["name"]: c["status"] for c in role["checks"]},
                         {"Time": "unknown", "Mode": "unknown", "Distance": "pass", "Eligibility": "pass"})
        self.assertEqual((role["status"], role["placed"]), ("Needs confirmation", "Recommended, ranked 1st"))
        self.assertTrue(role["confirm"])

    def test_a_change_shows_the_check_that_flipped(self):
        change = self.by["scenario_change"]["output"]["change"]
        self.assertEqual(change["left"], ["Digital access buddy"])
        self.assertIn({"title": "Digital access buddy", "check": "Mode", "before": "pass", "after": "fail"},
                      change["flips"])

    def test_no_result_gives_a_reason_per_role(self):
        out = self.by["no_viable_result"]["output"]
        self.assertEqual(out["recommended"], [])
        self.assertEqual(out["no_result"]["message"], "No suitable confirmed opportunity found.")
        self.assertEqual(len(out["no_result"]["reasons"]), len(load_catalogue()))

    def test_the_text_trace_and_the_fields_agree(self):
        for t in self.by.values():
            text = " ".join(t["actual"])
            for role in t["output"]["roles"]:
                self.assertIn(role["title"], text, t["title"])
            for title in t["output"]["recommended"]:
                self.assertIn(title, text, t["title"])


class Panel(unittest.TestCase):
    def setUp(self):
        self.report = run_tests()

    def test_all_eight_designed_behaviours_hold(self):
        self.assertEqual([t["number"] for t in self.report["tests"]], list(range(1, 9)))
        failing = [(t["title"], t["reason"]) for t in self.report["tests"] if t["result"] != "PASS"]
        self.assertEqual(failing, [])

    def test_every_record_is_complete(self):
        for t in self.report["tests"]:
            for f in FIELDS:
                self.assertTrue(t[f], f"Test {t['number']} has no {f}")

    def test_does_not_claim_real_world_effectiveness(self):
        d = self.report["disclaimer"]
        self.assertIn("do not show", d)
        self.assertIn("real world", d)

    def test_actual_is_written_from_output_not_from_expectation(self):
        by = {t["id"]: t for t in self.report["tests"]}
        t1 = " ".join(by["semantic_wording"]["actual"])
        self.assertIn('"technology" matches "get online"', t1)
        self.assertNotIn(by["semantic_wording"]["expected"], t1)
        t7 = " ".join(by["no_viable_result"]["actual"])
        self.assertIn("No suitable confirmed opportunity found.", t7)


class PanelCanFail(unittest.TestCase):
    def test_a_wrong_expectation_fails_with_a_reason(self):
        bad = copy.deepcopy(TESTS["hard_constraint"])
        bad["steps"][0]["expect"]["check"]["digital_access_buddy"]["mode"] = "pass"
        r = run_test(bad)
        self.assertEqual(r["result"], "FAIL")
        self.assertIn("mode check is pass", r["reason"])
        self.assertIn("got fail", r["reason"])

    def test_an_unknown_claim_is_refused(self):
        session = run_scenario(TESTS["semantic_wording"])
        with self.assertRaises(ValueError):
            check_step(session.steps[0], {"seems_good": True})

    def test_excludes_really_detects_invented_facts(self):
        bad = copy.deepcopy(TESTS["missing_information"])
        bad["steps"][0]["expect"]["text_excludes"]["form_filling_volunteer"] = ["Thursday evening"]
        self.assertEqual(run_test(bad)["result"], "FAIL")   # the record does state Thursday evening


class Behaviours(unittest.TestCase):
    def test_online_is_not_possible_is_understood(self):
        p = interpret("Online is not possible.")
        self.assertIs(p.requirement("online").value, False)
        self.assertEqual(p.unused, [])

    def test_plural_time_of_day_is_read_from_a_record(self):
        added = run_test(TESTS["evidence_integrity"])
        self.assertEqual(added["result"], "PASS")

    def test_extra_opportunity_never_leaks_into_the_catalogue(self):
        run_test(TESTS["evidence_integrity"])
        self.assertEqual(len(load_catalogue()), 7)
        self.assertEqual(len(BrokerageService().meta()["catalogue"]), 7)

    def test_no_result_is_said_and_explained_for_every_audience(self):
        r = broker(interpret(TESTS["no_viable_result"]["steps"][0]["statement"]), load_catalogue())
        for audience in ("volunteer", "coordinator", "panel"):
            nr = present(r, audience)["no_result"]
            self.assertEqual(nr["message"], "No suitable confirmed opportunity found.")
            self.assertEqual(len(nr["why"]), 7)

    def test_service_runs_a_test_with_its_extra_opportunity(self):
        t = TESTS["evidence_integrity"]
        views = BrokerageService().run_views(t["steps"], ("panel",),
                                             extra_opportunities=t["extra_opportunities"])
        titles = [x["title"] for x in views["panel"]["steps"][0]["output"]["trace"]["retrieval"]]
        self.assertIn("Tech help drop-in", titles)


if __name__ == "__main__":
    unittest.main()
