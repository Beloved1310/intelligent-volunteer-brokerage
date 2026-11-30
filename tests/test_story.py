"""The simulation story: the six steps, the circumstance change, the coordinator view and the
comparison with simple search. Tests the server-side story payloads, not the page. Run with:
    python -m unittest discover tests -v
"""
import json
import unittest
from pathlib import Path

from brokerage import Session, load_catalogue
from brokerage.claims import load_scenarios

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = load_catalogue()
STORY = next(s for s in load_scenarios() if s["id"] == "volunteer_story")
OPENING = STORY["steps"][0]["statement"]
CHANGE = STORY["steps"][1]["statement"]


def opening():
    s = Session(CATALOGUE)
    return s, s.describe(OPENING)


class Step1_WhatWeHeard(unittest.TestCase):
    def test_matches_the_brief(self):
        _, st = opening()
        h = st.to_dict("panel")["output"]["heard"]
        req = {r["label"]: r["value"] for r in h["requirements"]}
        pref = {r["label"]: r["value"] for r in h["preferences"]}
        self.assertEqual(req["Availability"], "weekday evenings")
        self.assertEqual(req["Mode"], "online or in person")
        self.assertEqual(req["Maximum travel"], "3 miles")
        self.assertEqual(req["Eligibility"], "safeguarding status unknown")
        self.assertEqual(pref, {"Activity": "one to one support", "Interest": "digital support"})

    def test_requirements_and_preferences_are_separate_and_inference_is_shown(self):
        _, st = opening()
        h = st.to_dict("panel")["output"]["heard"]
        self.assertNotIn("Activity", [r["label"] for r in h["requirements"]])
        mode = next(r for r in h["requirements"] if r["label"] == "Mode")
        self.assertEqual(mode["kind"], "inferred")            # in person is assumed, and says so
        self.assertIn("assumed", mode["note"])


class Steps2to6(unittest.TestCase):
    def setUp(self):
        _, st = opening()
        self.story = st.to_dict("panel")["output"]["story"]

    def test_considered_from_activities_not_titles(self):
        titles = [c["title"] for c in self.story["considered"]]
        for t in ("Digital access buddy", "Form-filling volunteer", "Digital skills facilitator"):
            self.assertIn(t, titles)
        not_considered = [n["title"] for n in self.story["not_considered"]]
        self.assertIn("Community café host", not_considered)
        # Matches only "one to one", how and not what: not put forward (the minimum bar).
        self.assertIn("Youth reading mentor", not_considered)
        ffv = next(c for c in self.story["considered"] if c["title"] == "Form-filling volunteer")
        said = {b["you_said"] for b in ffv["because"]}
        listing = {b["listing_says"] for b in ffv["because"]}
        self.assertTrue(said.isdisjoint(listing))            # linked across different words
        for b in ffv["because"]:
            self.assertNotIn(b["listing_says"], "Form-filling volunteer".lower())

    def test_no_implementation_details(self):
        text = json.dumps(self.story)
        for internal in ("one_to_one", "digital_support", "stem", "retriever", "concept"):
            self.assertNotIn(internal, text)

    def test_feasibility_has_four_checks_each(self):
        for row in self.story["feasibility"]:
            for name in ("availability", "mode", "distance", "eligibility"):
                self.assertIn(row["checks"][name]["status"], ("PASS", "FAIL", "UNKNOWN"), row["title"])

    def test_match_reasoning(self):
        fac = next(r for r in self.story["reasoning"] if r["title"] == "Digital skills facilitator")
        self.assertTrue(fac["conflicts"] and fac["evidence"])
        ffv = next(r for r in self.story["reasoning"] if r["title"] == "Form-filling volunteer")
        self.assertTrue(ffv["unknowns"])

    def test_recommendations_separate_fit_from_status(self):
        recs = self.story["recommendations"]
        self.assertLessEqual(len(recs), 3)
        for r in recs:
            self.assertIn(r["fit"], ("Strong fit", "Partial fit"))
            self.assertIn(r["status"], ("Confirmed", "Needs confirmation"))
            self.assertIn('"', r["evidence"])                  # quotes the listing
        ffv = next(r for r in recs if r["title"] == "Form-filling volunteer")
        self.assertEqual((ffv["fit"], ffv["status"]), ("Strong fit", "Needs confirmation"))

    def test_coordinator_action_is_actionable(self):
        ffv = next(a for a in self.story["coordinator_actions"]
                   if a["title"] == "Form-filling volunteer")
        self.assertEqual(ffv["confirm"], ["the venue is within the volunteer's 3-mile limit"])


class CircumstanceChange(unittest.TestCase):
    def test_previous_new_and_why(self):
        s, first = opening()
        self.assertIsNone(first.transition)
        t = s.describe(CHANGE).transition
        self.assertEqual(t["headline"], "Your circumstances changed.")
        self.assertEqual(t["what_changed"], ["You can no longer volunteer online."])
        self.assertEqual(t["previous"][0]["title"], "Digital access buddy")
        self.assertNotIn("Digital access buddy", [r["title"] for r in t["now"]])
        why = " ".join(t["why"])
        self.assertIn("still relevant", why)
        self.assertIn("no longer possible", why)

    def test_not_hard_coded(self):
        """A different change gives a different, equally evidenced transition."""
        s, _ = opening()
        t = s.describe("I can no longer volunteer in person.").transition
        self.assertEqual(t["what_changed"], ["You can no longer volunteer in person."])
        now = [r["title"] for r in t["now"]]
        self.assertIn("Digital access buddy", now)          # online, so still possible
        self.assertNotIn("Form-filling volunteer", now)     # in person, so no longer possible
        self.assertTrue(any("Form-filling volunteer" in w and "no longer possible" in w for w in t["why"]))
        for path in (ROOT / "brokerage").glob("*.py"):
            src = path.read_text(encoding="utf-8")
            for title in ("Digital access buddy", "Youth reading mentor", "Form-filling volunteer"):
                self.assertNotIn(title, src, f"{path.name} mentions {title}")
        for path in (ROOT / "frontend" / "src").rglob("*.ts*"):
            src = path.read_text(encoding="utf-8")
            for title in ("Digital access buddy", "Youth reading mentor", "Form-filling volunteer"):
                self.assertNotIn(title, src, f"{path.name} mentions {title}")

    def test_toggle_back(self):
        s, _ = opening()
        s.describe(CHANGE)
        t = s.describe("I can volunteer online again.").transition
        self.assertEqual(t["what_changed"], ["You can now volunteer online."])
        self.assertEqual(t["now"][0]["title"], "Digital access buddy")


class CoordinatorMode(unittest.TestCase):
    def test_supports_decisions_rather_than_repeating(self):
        s, _ = opening()
        st = s.describe(CHANGE)
        recs = st.to_dict("coordinator")["output"]["recommendations"]
        for r in recs:
            b = r["brief"]
            self.assertTrue(b["why_considered"] and b["rank_reason"] and b["why_matched"])
            self.assertNotEqual(b["why_considered"], r["volunteer_sees"]["why"])
        self.assertNotIn("Youth reading mentor", [r["title"] for r in recs])   # format only: not recommended
        reading = Session(load_catalogue()).describe(
            "I'd like to help a young person with their reading, one to one. I can only volunteer on weekday "
            "evenings, in person, and I can't travel more than three miles. I don't know if my safeguarding "
            "clearance is valid for a new role.")
        youth = next(r for r in reading.to_dict("coordinator")["output"]["recommendations"]
                     if r["title"] == "Youth reading mentor")["brief"]
        self.assertEqual(youth["eligibility"], "Needs confirmation")
        self.assertIn("the volunteer's safeguarding clearance is valid for this role",
                      youth["confirm_before_referral"])
        self.assertEqual(youth["resolvable_credentials"], ["safeguarding_clearance"])


class CoordinatorUpdate(unittest.TestCase):
    """After a change, the coordinator is told in one line what changed (decision 08)."""

    def setUp(self):
        self.s, self.first = opening()
        self.step = self.s.describe(CHANGE)
        self.update = self.step.to_dict("coordinator")["update"]

    def test_nothing_to_report_on_the_first_step(self):
        self.assertIsNone(self.first.to_dict("coordinator")["update"])

    def test_it_says_what_changed_about_the_volunteer_not_to_them(self):
        self.assertEqual(self.update["headline"], "Updated request:")
        self.assertTrue(self.update["what_changed"])
        for sentence in self.update["what_changed"]:
            self.assertFalse(sentence.startswith(("You ", "Your ")), sentence)

    def test_moved_roles_say_where_they_were(self):
        left = self.step.changes["recommendations"]["left"]
        self.assertTrue(left)
        for i in left:
            self.assertIn(self.step.result.by_id(i).opportunity.title, self.update["was"])
        self.assertEqual(set(self.update), {"headline", "what_changed", "was"})

    def test_only_the_coordinator_gets_it(self):
        for audience in ("volunteer", "panel"):
            self.assertNotIn("update", self.step.to_dict(audience))


class CompareWithSimpleSearch(unittest.TestCase):
    def test_two_lessons_from_the_same_data(self):
        s, first = opening()
        lessons = first.baseline["lessons"]
        self.assertTrue(lessons["relevance_is_not_feasibility"])
        self.assertTrue(lessons["keyword_is_not_brokerage"])
        after = s.describe(CHANGE).baseline["lessons"]
        self.assertTrue(any("Digital access buddy" in x and "not possible" in x
                            for x in after["relevance_is_not_feasibility"]))
        self.assertTrue(any("Digital skills facilitator first" in x for x in after["keyword_is_not_brokerage"]))


class ChecksLeadWithTheOutcome(unittest.TestCase):
    """Step 3 opens with the outcome and one line per role naming only what stopped or held it up."""

    def setUp(self):
        _, first = opening()
        self.story = first.to_dict("panel")["output"]["story"]

    def test_the_outcome_is_counted_in_reading_order(self):
        got = [(o["status"], o["count"], o["label"]) for o in self.story["checks_outcome"]]
        self.assertEqual(got, [("confirmed", 3, "confirmed"), ("needs_checking", 2, "need checking"),
                               ("excluded", 2, "ruled out")])
        self.assertEqual(sum(o["count"] for o in self.story["checks_outcome"]), len(self.story["feasibility"]))

    def test_each_role_names_only_its_failed_or_unknown_checks(self):
        roles = {r["title"]: r for o in self.story["checks_outcome"] for r in o["roles"]}
        self.assertEqual(roles["Digital access buddy"]["problems"], [])          # all passed: nothing to say
        self.assertEqual([(p["check"], p["status"]) for p in roles["Community café host"]["problems"]],
                         [("availability", "fail")])
        self.assertEqual([(p["check"], p["status"]) for p in roles["Form-filling volunteer"]["problems"]],
                         [("distance", "unknown")])
        for r in roles.values():
            self.assertNotIn("pass", [p["status"] for p in r["problems"]], r["title"])   # "None listed" is a pass


if __name__ == "__main__":
    unittest.main()


class LayersNameEachConceptsKind(unittest.TestCase):
    """The evidence page labels each concept Activity, Format or Who it supports. The kind comes from the
    concept map, so "one to one support" is a format, never shown as an activity (decision 11)."""

    def setUp(self):
        _, first = opening()
        self.layers = first.to_dict("panel")["output"]["layers"]

    def test_the_volunteer_s_wishes_carry_their_kind(self):
        kinds = {p["label"]: p["concept_kind"] for p in self.layers["interpreted"]["preferences"]}
        self.assertEqual(kinds["one to one support"], "format")
        self.assertEqual(kinds["digital support"], "activity")

    def test_every_derived_concept_has_a_kind(self):
        for role in self.layers["derived"]:
            self.assertEqual(set(role["concept_kinds"]), set(role["concepts"]), role["title"])
        buddy = next(r for r in self.layers["derived"] if r["title"] == "Digital access buddy")
        self.assertEqual(buddy["concept_kinds"]["work with adults"], "audience")
