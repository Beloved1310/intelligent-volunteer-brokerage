"""Reliability: bad input fails early with a clear message, and nothing is silently dropped.
Run with:
    python -m unittest discover tests -v
"""
import json
from pathlib import Path
import unittest

import app
from brokerage import BrokerageService, Session, interpret, load_catalogue
from brokerage import claims
from brokerage.cases import load_case
from brokerage.vocabulary import CREDENTIAL_STATUSES
from brokerage.corrections import apply_correction
from brokerage.pipeline import broker, ranking_under
from brokerage.simulation import ACTIONS, run_scenario
from brokerage.heard import HEARD_NO_CHANGE, HEARD_NOTHING
from brokerage.validation import EMPTY, MAX_STATEMENT_CHARS, NO_WORDS, NOT_TEXT, clean_statement, too_long
from fixtures import CASE_A, CASE_B, LocalServer

CATALOGUE = load_catalogue()
DESCRIBE_A = [{"action": "describe", "statement": CASE_A}]


class ServiceRejectsBadRequests(unittest.TestCase):
    service = BrokerageService()

    def rejects(self, body, words):
        with self.assertRaises(ValueError) as cm:
            self.service.handle_run(body)
        self.assertIn(words, str(cm.exception))

    def test_the_body_must_be_an_object(self):
        self.rejects([1, 2], "JSON object")
        self.rejects("steps", "JSON object")

    def test_steps_must_be_a_list(self):
        self.rejects({"steps": "describe"}, "'steps' must be a list")

    def test_unknown_policy_names_the_choices(self):
        self.rejects({"steps": DESCRIBE_A, "policy": "newest"}, "confirmed_first")

    def test_unknown_audience_is_rejected(self):
        self.rejects({"steps": DESCRIBE_A, "audiences": ["public"]}, "Unknown audience")
        self.rejects({"steps": DESCRIBE_A, "audience": "public"}, "Unknown audience")
        self.rejects({"steps": DESCRIBE_A, "audiences": []}, "non-empty list")

    def test_extra_opportunities_must_be_a_list(self):
        self.rejects({"steps": DESCRIBE_A, "audiences": ["panel"], "extra_opportunities": {}},
                     "must be a list")

    def test_a_valid_request_still_works(self):
        out = self.service.handle_run({"steps": DESCRIBE_A, "audiences": ["volunteer", "panel"]})
        self.assertEqual(set(out), {"volunteer", "panel"})
        self.assertEqual(out["panel"]["steps"][0]["top"][0], "Digital access buddy")


class StatementsAreCleaned(unittest.TestCase):
    """What a person types is trimmed and checked in one place (brokerage/validation.py) before any
    rule reads it: the first request, a change of circumstances and direct API calls alike."""
    service = BrokerageService()

    def journey(self, *statements):
        steps = [{"action": "describe", "statement": t} for t in statements]
        return self.service.handle_run({"steps": steps, "audiences": ["panel"]})["panel"]["steps"]

    def test_spaces_and_invisible_characters_are_removed(self):
        self.assertEqual(clean_statement("  I can  do\tweekday\u200b evenings.\x00  "), "I can do weekday evenings.")

    def test_line_breaks_survive_because_they_end_sentences(self):
        self.assertEqual(clean_statement("Weekday evenings\r\n\r\n  One to one  "), "Weekday evenings\nOne to one")

    def test_the_journey_keeps_the_cleaned_words(self):
        """Case A and Case B, padded and spaced out, are read and recorded exactly as the clean text."""
        steps = self.journey(f"   {CASE_A}\n\n", "  " + CASE_B.replace(" ", "   "))
        self.assertEqual(steps[0]["detail"]["statement"], CASE_A)
        self.assertEqual(steps[1]["detail"]["statement"], CASE_B)
        clean = self.journey(CASE_A, CASE_B)
        self.assertEqual(steps[1]["top"], clean[1]["top"])

    def test_each_kind_of_bad_statement_gets_a_readable_message(self):
        TOO_LONG = "a" * (MAX_STATEMENT_CHARS + 1)
        for statement, message in (("   \n ", EMPTY), ("?! 123", NO_WORDS), (["words"], NOT_TEXT),
                                   (None, NOT_TEXT),
                                   (TOO_LONG, too_long(MAX_STATEMENT_CHARS + 1))):
            with self.subTest(statement=str(statement)[:20]), self.assertRaises(ValueError) as cm:
                self.journey(statement)
            self.assertEqual(str(cm.exception), message)
        for statement in ("   ", "a" * (MAX_STATEMENT_CHARS + 1)):   # a change of circumstances too
            with self.assertRaises(ValueError):
                self.journey(CASE_A, statement)

    def test_the_limit_is_on_the_cleaned_text(self):
        self.assertEqual(len(clean_statement("a" * MAX_STATEMENT_CHARS)), MAX_STATEMENT_CHARS)
        self.assertEqual(len(clean_statement("  " + "a" * MAX_STATEMENT_CHARS + "  ")), MAX_STATEMENT_CHARS)

    def test_the_page_is_told_the_limit(self):
        self.assertEqual(self.service.meta()["vocabulary"]["max_statement_chars"], MAX_STATEMENT_CHARS)


class NothingRecognisedIsSaid(unittest.TestCase):
    """Unfamiliar wording is never refused (decision 01), but when nothing at all is recognised the
    person is told so, and what the broker can read."""
    service = StatementsAreCleaned.service
    journey = StatementsAreCleaned.journey

    def heard(self, step):
        return step["output"]["heard"]["nothing_heard"]

    def test_a_first_statement_with_nothing_recognised(self):
        self.assertEqual(self.heard(self.journey("I like cheese.")[0]), HEARD_NOTHING)

    def test_a_change_with_nothing_recognised_changes_nothing(self):
        steps = self.journey(CASE_A, "I like cheese.")
        self.assertEqual(self.heard(steps[1]), HEARD_NO_CHANGE)
        self.assertEqual(steps[1]["top"], steps[0]["top"])

    def test_the_supplied_cases_are_recognised(self):
        steps = self.journey(CASE_A, CASE_B)
        self.assertEqual([self.heard(s) for s in steps], ["", ""])


class CorrectionsAreValidated(unittest.TestCase):
    needs = interpret(CASE_A)

    def rejects(self, field, value, words):
        with self.assertRaises(ValueError) as cm:
            apply_correction(self.needs, field, value)
        self.assertIn(words, str(cm.exception))

    def test_unknown_days_and_periods_are_not_silently_dropped(self):
        self.rejects("days", ["Monday"], "Unknown days")
        self.rejects("periods", ["night"], "Unknown periods")
        self.rejects("days", "Mon", "must be a list")

    def test_credential_status_must_be_known(self):
        self.rejects("credential.safeguarding_clearance", "maybe", "Unknown credential status")
        for status in (*CREDENTIAL_STATUSES, None):
            apply_correction(self.needs, "credential.safeguarding_clearance", status)

    def test_distance_and_weights_must_make_sense(self):
        self.rejects("max_distance_miles", -1, "zero or more")
        self.rejects("max_distance_miles", float("nan"), "zero or more")
        self.rejects("preference.digital_support", 0, "above zero")

    def test_concepts_must_exist(self):
        self.rejects("preference.astronomy", 1, "Unknown concept")
        self.rejects("avoid.prefers_online", True, "Unknown concept")   # a mode is not an activity

    def test_mode_must_be_a_boolean(self):
        self.rejects("online", "no", "true, false or null")

    def test_valid_corrections_still_apply(self):
        fixed = apply_correction(self.needs, "days", ["Fri", "Mon"])
        self.assertEqual(fixed.requirement("days").value, ("Mon", "Fri"))
        self.assertIsNone(apply_correction(self.needs, "online", None).requirement("online").value)


class JourneysAreValidated(unittest.TestCase):
    def rejects(self, scenario, words):
        with self.assertRaises(ValueError) as cm:
            run_scenario(scenario, CATALOGUE)
        self.assertIn(words, str(cm.exception))

    def test_malformed_steps(self):
        self.rejects({"steps": {"action": "describe"}}, "list of steps")
        self.rejects({"steps": ["describe"]}, "must be an object")
        self.rejects({"steps": [{"action": "shout"}]}, "Unknown scenario action")
        self.rejects({"steps": [{"action": "describe"}]}, "needs ['statement']")

    def test_every_action_is_listed_once(self):
        self.assertEqual(set(ACTIONS), {"describe", "correct", "verify_credential",
                                        "set_availability", "set_policy"})

    def test_unknown_policy_fails_before_any_step(self):
        with self.assertRaises(ValueError):
            Session(CATALOGUE, policy="newest")


class RankingIsPure(unittest.TestCase):
    def test_the_other_policy_changes_nothing(self):
        result = broker(interpret(CASE_A), CATALOGUE)
        before = [(e.opportunity.id, e.rank, e.ranking and e.ranking.reason) for e in result.evaluations]
        ranking_under(result, "fit_first")
        after = [(e.opportunity.id, e.rank, e.ranking and e.ranking.reason) for e in result.evaluations]
        self.assertEqual(before, after)


class ResultGroupsArePartitions(unittest.TestCase):
    def test_every_opportunity_is_in_exactly_one_group(self):
        for statement in (CASE_A, load_case("B")["statement"]):
            result = broker(interpret(statement), CATALOGUE)
            groups = [[e.opportunity.id for e in result.recommended],
                      [e.opportunity.id for e in result.feasible_not_recommended],
                      [e.opportunity.id for e in result.infeasible]]
            flat = [i for g in groups for i in g]
            self.assertEqual(sorted(flat), sorted(o.id for o in CATALOGUE))


class EvaluationRegistry(unittest.TestCase):
    def test_every_key_has_a_checker_and_is_documented(self):
        self.assertEqual(claims.KNOWN_KEYS, frozenset(claims.CHECKERS))
        for key in claims.CHECKERS:
            self.assertIn(key, claims.__doc__, f"{key} is not documented")


class ServerRobustness(LocalServer, unittest.TestCase):
    def request(self, method, path, body=None, headers=None):
        status, _, data = self.send(method, path, body, headers)
        return status, data

    def test_bad_bodies_are_400_not_a_crash(self):
        for body in (b"[1, 2]", b"not json", b'"text"', b'{"steps": 3}'):
            status, data = self.request("POST", "/api/run", body)
            self.assertEqual(status, 400, body)
            self.assertIn("error", json.loads(data))

    def test_bad_content_length(self):
        status, _ = self.request("POST", "/api/run", b"{}", {"Content-Length": "-5"})
        self.assertEqual(status, 400)

    def test_too_large(self):
        status, _ = self.request("POST", "/api/run", b"{}", {"Content-Length": str(app.MAX_BODY + 1)})
        self.assertEqual(status, 413)

    def test_query_strings_do_not_change_the_route(self):
        status, data = self.request("GET", "/api/meta?refresh=1")
        self.assertEqual(status, 200)
        self.assertIn("policies", json.loads(data))

    def test_without_a_build_pages_say_how_to_build_and_the_api_still_runs(self):
        """There is one interface. With no build there is no fallback page, only instructions."""
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(app, "NEXT_BUILD", Path(empty)):
            status, body = self.request("GET", "/")
            self.assertEqual(status, 503)
            self.assertIn(b"npm run build", body)
            self.assertEqual(self.request("GET", "/api/meta")[0], 200)

    def test_nothing_outside_the_static_root_is_served(self):
        """Run against a stand-in build, so the result doesn't depend on frontend/out existing."""
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as build, mock.patch.object(app, "NEXT_BUILD", Path(build)):
            (Path(build) / "index.html").write_text("<!doctype html>", encoding="utf-8")
            for path in ("/../app.py", "/%2e%2e/app.py", "/../../etc/passwd"):
                status, data = self.request("GET", path)
                self.assertEqual(status, 404, path)
                self.assertNotIn(b"BaseHTTPRequestHandler", data)

    def test_a_valid_run(self):
        body = json.dumps({"steps": DESCRIBE_A, "audiences": ["volunteer"]}).encode()
        status, data = self.request("POST", "/api/run", body)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(data)["volunteer"]["steps"][0]["output"]["recommendations"])


if __name__ == "__main__":
    unittest.main()


class FrontendContract(unittest.TestCase):
    """Fields the Next.js interface reads instead of guessing (frontend/src/lib/types.ts)."""

    @classmethod
    def setUpClass(cls):
        service = BrokerageService()
        cls.meta = service.meta()
        steps = DESCRIBE_A + [{"action": "describe", "statement": load_case("B")["statement"]}]
        cls.steps = service.handle_run({"steps": steps, "audiences": ["panel"]})["panel"]["steps"]

    def test_every_badge_label_the_server_sends_has_a_tone(self):
        """The page colours a badge only from meta.labels.tones, so every label in a badge field
        must be listed there, across every scenario and audience."""
        tones = self.meta["labels"]["tones"]
        seen = set()
        for sc in self.meta["scenarios"]:
            out = BrokerageService().handle_run({"steps": sc["steps"], "audiences": ["panel", "volunteer"]})
            for step in out["panel"]["steps"]:
                for row in step["output"]["story"]["feasibility"]:
                    seen |= {row["fit"], row["result"]} | {c["shown"] for c in row["checks"].values() if c}
            for step in out["volunteer"]["steps"]:
                for r in step["output"].get("recommendations", []):
                    seen |= {r["fit"], r["status"]}
        self.assertTrue(seen)
        self.assertLessEqual(seen, set(tones), f"no tone for {seen - set(tones)}")

    def test_check_names_come_in_table_order(self):
        self.assertEqual(list(self.meta["labels"]["checks"]), ["availability", "mode", "distance", "eligibility"])

    def test_requirements_have_stable_ids(self):
        ids = [r["id"] for r in self.steps[0]["output"]["heard"]["requirements"]]
        self.assertEqual(ids[:4], ["availability", "mode", "distance", "eligibility"])

    def test_vocabulary_carries_the_softer_weight_and_statuses(self):
        vocab = self.meta["vocabulary"]
        self.assertEqual(vocab["hedged_weight"], 0.5)
        self.assertEqual(vocab["credential_statuses"], list(CREDENTIAL_STATUSES))

    def test_keyword_rows_carry_the_brokers_label(self):
        labels = {k["title"]: k["brokerage_label"] for k in self.steps[1]["baseline"]["keyword_results"]}
        self.assertEqual(labels.get("Digital access buddy"), "Excluded")   # Case B: online is no longer possible
        self.assertLessEqual(set(labels.values()), {"Confirmed", "Needs confirmation", "Excluded", "Not relevant"})

    def test_reasoning_lists_what_still_blocks_referral(self):
        reasoning = {r["title"]: r["unknowns"] for r in self.steps[1]["output"]["story"]["reasoning"]}
        self.assertTrue(any("distance" in u for u in reasoning["Form-filling volunteer"]))
