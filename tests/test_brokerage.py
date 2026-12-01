"""Behaviour tests for the brokerage application, one group per functional requirement.
The pipeline is tested without the interface (FR14). Run with:
    python -m unittest discover tests -v
"""
import json
import unittest
from pathlib import Path

from brokerage import Session, broker, interpret, load_catalogue, present, run_scenario
from brokerage.baseline import compare_with_brokerage, keyword_search
from brokerage.catalogue import load_raw_catalogue
from brokerage.concepts import find_concepts
from brokerage.vocabulary import (CONFIRMED, DERIVED, INFERRED, NEEDS_CHECKING, NOT_RELEVANT, RECORD,
                                  RELEVANT_INFEASIBLE, RELEVANT_UNCERTAIN, STRONG_AND_FEASIBLE, UNKNOWN,
                                  WEAK_AND_FEASIBLE)
from brokerage.retrieval import retrieve
from fixtures import CASE_A, WITH_ENGLISH

DATA = Path(__file__).resolve().parent.parent / "data"
CATALOGUE = load_catalogue(DATA / "opportunities.json")
SCENARIOS = {s["id"]: s for s in json.loads((DATA / "scenarios.json").read_text())["scenarios"]}
FR1_EXAMPLE = ("I would like to help people one to one, ideally using my digital skills. I can only "
               "volunteer weekday evenings. Online is fine, but I cannot travel more than three "
               "miles.")
CASE_B_UPDATE = "I can no longer volunteer online. Everything else stays the same."


def rec_ids(result):
    return [a.opportunity.id for a in result.recommended]


def check(a, name):
    return next(c for c in a.checks if c.name == name)


class FR1_FR2_Interpretation(unittest.TestCase):
    def setUp(self):
        self.p = interpret(CASE_A)

    def test_fr1_example_statement(self):
        p = interpret(FR1_EXAMPLE)
        self.assertEqual(p.requirement("days").value, ("Mon", "Tue", "Wed", "Thu", "Fri"))
        self.assertEqual(p.requirement("max_distance_miles").value, 3)
        self.assertIs(p.requirement("online").value, True)
        self.assertEqual(set(p.preferences), {"one_to_one", "digital_support"})
        self.assertEqual(p.unused, [])

    def test_curly_apostrophes(self):
        p = interpret("I can’t travel more than two miles and I’d like to help with reading.")
        self.assertEqual(p.requirement("max_distance_miles").value, 2)

    def test_hard_constraints_read_from_words(self):
        self.assertEqual(self.p.requirement("periods").value, ("evening",))
        self.assertIs(self.p.requirement("online").value, True)

    def test_inference_is_labelled_and_listed_as_uncertain(self):
        f = self.p.requirement("in_person")
        self.assertEqual((f.value, f.source), (True, INFERRED))
        unknown = present(broker(self.p, CATALOGUE))["interpretation"]["unknown"]
        self.assertIn("in_person", [u["field"] for u in unknown])

    def test_uncertain_credential_stays_unknown(self):
        self.assertEqual(self.p.credential("safeguarding_clearance").value, "unknown")

    def test_preferences_and_hedge(self):
        self.assertEqual(self.p.preferences["one_to_one"].weight, 1.0)
        self.assertEqual(self.p.preferences["digital_support"].weight, 0.5)  # "ideally"

    def test_mode_can_be_a_preference(self):
        p = interpret("I would prefer to volunteer online, helping with computers.")
        self.assertIn("prefers_online", p.preferences)
        self.assertIs(p.requirement("online").value, True)
        self.assertIsNone(p.requirement("in_person").value)

    def test_preferring_not_is_not_a_preference(self):
        p = interpret("I'd rather not volunteer online.")
        self.assertNotIn("prefers_online", p.preferences)
        self.assertIs(p.requirement("online").value, False)

    def test_a_no_is_never_read_as_a_wish(self):
        """'I can't do group work' was once read as wanting group work (decision 02)."""
        for s in ("I can't do group work.", "I cannot do group work.", "No group work, please.",
                  "Group work isn't for me.", "I'm not good in groups.",
                  "I'd like to help with digital skills, but I can't do group work.",
                  "I want to help adults with digital skills, not in a group."):
            p = interpret(s)
            self.assertNotIn("group", p.preferences, s)
            self.assertIn("group", p.avoid, s)

    def test_a_no_reaches_only_its_own_phrase(self):
        p = interpret("I want digital support and don't want group work.")
        self.assertIn("digital_support", p.preferences)
        self.assertEqual(set(p.avoid), {"group"})

    def test_a_contrast_is_neither_a_wish_nor_a_refusal(self):
        for s in ("I'd like to help one to one rather than in a group.",
                  "I would prefer an individual activity rather than being responsible for a whole group."):
            p = interpret(s)
            self.assertIn("one_to_one", p.preferences, s)
            self.assertNotIn("group", p.preferences, s)
            self.assertNotIn("group", p.avoid, s)

    def test_words_that_only_look_negative_stay_wishes(self):
        for s in ("I don't mind group work.", "I can't wait to do group work.",
                  "Not only one to one, I like group work too."):
            p = interpret(s)
            self.assertIn("group", p.preferences, s)
            self.assertNotIn("group", p.avoid, s)

    def test_a_listing_s_no_is_respected(self):
        self.assertEqual(find_concepts("You will work with a small group rather than individual "
                                       "participants."), {"group": ["group"], "one_to_one": ["individual"]})
        from brokerage.concepts import DEFAULT_MAP
        self.assertEqual(DEFAULT_MAP.find_affirmed("You will work with a small group rather than "
                                                   "individual participants."), {"group": ["group"]})

    def test_cannot_travel_does_not_infer_online(self):
        p = interpret("I can't travel at all.")
        self.assertIs(p.requirement("in_person").value, False)
        self.assertIsNone(p.requirement("online").value)

    def test_a_day_range_covers_every_day_in_it(self):
        for said in ("Monday to Friday", "Mon-Fri", "Monday through Friday"):
            self.assertEqual(interpret(f"I'm free {said}.").requirement("days").value,
                             ("Mon", "Tue", "Wed", "Thu", "Fri"), said)
        self.assertEqual(interpret("Friday to Sunday.").requirement("days").value, ("Fri", "Sat", "Sun"))
        self.assertEqual(interpret("Monday and Friday.").requirement("days").value, ("Mon", "Fri"))

    def test_a_mode_a_few_words_after_the_verb_is_heard(self):
        self.assertIs(interpret("Happy to do it remotely.").requirement("online").value, True)
        self.assertIs(interpret("I can't do it online.").requirement("online").value, False)

    def test_a_mode_is_not_read_across_a_conjunction(self):
        """'can't travel so online works' rules out travel, not online."""
        p = interpret("I can't travel so online works.")
        self.assertIs(p.requirement("in_person").value, False)
        self.assertIsNot(p.requirement("online").value, False)

    def test_a_travel_time_is_heard_but_not_turned_into_miles(self):
        """Converting minutes to miles would invent a fact (decision 03)."""
        p = interpret("I don't want to go further than a 10 minute drive.")
        dist = p.requirement("max_distance_miles")
        self.assertIsNone(dist.value)
        self.assertEqual(dist.evidence[0].quote, "10 minute drive")
        self.assertEqual(p.requirement("in_person").source, INFERRED)
        self.assertEqual(p.unused, [])

    def test_saying_both_leaves_the_fact_unknown(self):
        """Conflicting signals in one statement: neither wins, both are kept (decision 03)."""
        for statement, field in (("Online is fine. I can't volunteer online.", "online"),
                                 ("I can do weekdays. I cannot do weekdays.", "days"),
                                 ("Online only. I can travel.", "in_person")):
            f = interpret(statement).requirement(field)
            self.assertIsNone(f.value, statement)
            self.assertTrue(f.conflict, statement)
            self.assertEqual(len(f.evidence), 2, statement)
            self.assertIn("said both", f.note)

    def test_a_change_word_makes_it_an_update_not_a_conflict(self):
        f = interpret("Online is fine. I can no longer volunteer online.").requirement("online")
        self.assertIs(f.value, False)
        self.assertFalse(f.conflict)

    def test_an_exception_is_not_a_conflict(self):
        f = interpret("Weekdays, but not Wednesday.").requirement("days")
        self.assertEqual(f.value, ("Mon", "Tue", "Thu", "Fri"))
        self.assertFalse(f.conflict)

    def test_saying_both_about_clearance_is_unknown_not_not_held(self):
        f = interpret("I have a DBS check. I don't have a DBS check.").credential("safeguarding_clearance")
        self.assertEqual(f.value, "unknown")
        self.assertTrue(f.conflict)

    def test_a_later_statement_still_updates_an_earlier_one(self):
        """Only one statement contradicting itself is a conflict. A later step is a change (Case B)."""
        p = interpret(CASE_B_UPDATE, prior=interpret("Online is fine."))
        self.assertIs(p.requirement("online").value, False)
        self.assertFalse(p.requirement("online").conflict)

    def test_delivery_mode_is_not_an_activity(self):
        self.assertNotIn("digital_support", interpret("Online is fine.").preferences)

    def test_nothing_invented_from_silence(self):
        p = interpret("I'd love to help with reading.")
        for name in ("days", "periods", "online", "in_person", "max_distance_miles"):
            self.assertIsNone(p.requirement(name).value, name)

    def test_unused_words_are_reported(self):
        self.assertEqual(interpret("My cat is called Biscuit.").unused, ["My cat is called Biscuit."])

    def test_update_carries_over_and_overrides(self):
        p = interpret(CASE_B_UPDATE, prior=self.p)
        self.assertIs(p.requirement("online").value, False)
        self.assertTrue(p.requirement("days").carried)
        self.assertEqual(p.unused, [])

    def test_a_new_travel_limit_keeps_what_was_said_about_mode(self):
        """'In person only' was said; a later travel limit must not turn it into an assumption."""
        p = interpret("I can now only travel 1 mile.", prior=interpret("I can volunteer in person only."))
        self.assertIs(p.requirement("in_person").value, True)
        self.assertNotEqual(p.requirement("in_person").source, INFERRED)
        self.assertTrue(p.requirement("in_person").carried)

    def test_additive_availability(self):
        p = interpret("Actually I can do Thursday evenings too.",
                      prior=interpret("I'm free on Saturday mornings."))
        self.assertEqual(p.requirement("days").value, ("Thu", "Sat"))

    def test_claimed_credential_is_not_verified(self):
        self.assertEqual(interpret("I have a DBS check.").credential("safeguarding_clearance").value,
                         "claimed")

    def test_saying_verified_is_still_only_a_claim(self):
        said = interpret("My safeguarding clearance is verified.").credential("safeguarding_clearance")
        self.assertEqual(said.value, "claimed")


class FR3_OpportunityLayers(unittest.TestCase):
    def test_parsed_attributes_match_the_transcription(self):
        for opp, raw in zip(CATALOGUE, load_raw_catalogue(DATA / "opportunities.json")):
            s = raw["structured"]
            self.assertEqual((opp.day, opp.period, opp.mode, opp.distance_miles,
                              list(opp.requirements)),
                             (s["day"], s["period"], s["mode"], s["distance_miles"],
                              s["requirements"]), opp.id)

    def test_record_vs_derived(self):
        by = {o.id: o for o in CATALOGUE}
        self.assertEqual(by["digital_access_buddy"].attr("mode").provenance, RECORD)  # "online"
        self.assertEqual(by["form_filling_volunteer"].attr("mode").provenance, RECORD)  # "in person"
        cafe = by["community_cafe_host"].attr("mode")
        self.assertEqual((cafe.value, cafe.provenance), ("in_person", DERIVED))  # only "1 mile"

    def test_derived_attribute_surfaces_as_assumption(self):
        a = broker(interpret(CASE_A), CATALOGUE).by_id("digital_skills_facilitator")
        self.assertTrue(any(s.startswith("Listing:") and "in person is assumed" in s for s in a.assumptions))


class FR4_Retrieval(unittest.TestCase):
    def test_different_wording_same_concepts(self):
        v = find_concepts("help people individually with technology")
        o = find_concepts("support adults individually to get online and use everyday services")
        self.assertTrue({"one_to_one", "digital_support"} <= set(v) & set(o))

    def test_word_forms(self):
        self.assertIn("digital_support", find_concepts("I'm good with computers"))
        self.assertIn("digital_support", find_concepts("happy to help with computing"))

    def test_retrieval_returns_candidates_only(self):
        rs = {r.opportunity.id: r for r in retrieve(CATALOGUE, interpret(CASE_A))}
        self.assertTrue(rs["digital_access_buddy"].shared)
        self.assertFalse(rs["food_parcel_packer"].shared)
        self.assertEqual(broker(interpret(CASE_A), CATALOGUE).by_id("food_parcel_packer").match_level,
                         NOT_RELEVANT)


class FR5_Feasibility(unittest.TestCase):
    def test_missing_distance_is_unknown_not_pass(self):
        a = broker(interpret(CASE_A), CATALOGUE).by_id("form_filling_volunteer")
        self.assertEqual(check(a, "distance").status, UNKNOWN)
        self.assertEqual(a.feasibility.status, NEEDS_CHECKING)

    def test_no_travel_limit_means_unknown(self):
        a = broker(interpret("I like reading. I can do in person on Thursday evenings."),
                   CATALOGUE).by_id("youth_reading_mentor")
        self.assertEqual(check(a, "distance").status, UNKNOWN)

    def test_a_travel_time_leaves_distance_to_confirm(self):
        a = broker(interpret("I'd like to help people one to one. Weekday evenings, no more than "
                             "a 10 minute drive."), CATALOGUE).by_id("digital_skills_facilitator")
        c = check(a, "distance")
        self.assertEqual(c.status, UNKNOWN)
        self.assertIn("10 minute drive", c.detail)

    def test_saying_both_asks_the_volunteer_instead_of_excluding(self):
        a = broker(interpret("I'd like to help people one to one with digital skills. Weekday "
                             "evenings. Online is fine. I can't volunteer online."),
                   CATALOGUE).by_id("digital_access_buddy")
        c = check(a, "mode")
        self.assertEqual(c.status, UNKNOWN)
        self.assertIn("said both", c.detail)
        self.assertEqual(a.feasibility.status, NEEDS_CHECKING)
        self.assertEqual(a.uncertainties[0].side, "volunteer")

    def test_distance_limit_fails(self):
        self.assertEqual(broker(interpret(WITH_ENGLISH), CATALOGUE).by_id("conversation_partner").match_level,
                         RELEVANT_INFEASIBLE)

    def test_ruled_out_activity_excludes(self):
        r = broker(interpret("I'd like to help people one to one, but I don't want to work with "
                             "children. Weekday evenings, in person, up to 3 miles."), CATALOGUE)
        a = r.by_id("youth_reading_mentor")
        self.assertTrue(a.candidate)                 # relevant: one to one
        self.assertEqual(a.match_level, RELEVANT_INFEASIBLE)  # but ruled out by the volunteer
        self.assertEqual(check(a, "exclusions").status, "fail")


class FR6_FR7_FitAndRanking(unittest.TestCase):
    def setUp(self):
        self.r = broker(interpret(CASE_A), CATALOGUE)

    def test_four_categories(self):
        self.assertEqual(self.r.by_id("digital_access_buddy").match_level, STRONG_AND_FEASIBLE)
        self.assertEqual(self.r.by_id("digital_skills_facilitator").match_level, WEAK_AND_FEASIBLE)
        self.assertEqual(self.r.by_id("form_filling_volunteer").match_level, RELEVANT_UNCERTAIN)
        self.assertEqual(broker(interpret(WITH_ENGLISH), CATALOGUE).by_id("conversation_partner").match_level,
                         RELEVANT_INFEASIBLE)

    def test_format_only_is_not_recommended(self):
        """The minimum bar: Case A asks for digital support, one to one. Conversation partner matches
        only "one to one" (how, not what), so it is not put forward, ranked or recommended."""
        a = self.r.by_id("conversation_partner")
        self.assertEqual(a.relevance.level, "format_only")
        self.assertFalse(a.candidate)
        self.assertEqual(a.match_level, NOT_RELEVANT)
        self.assertIsNone(a.ranking)
        self.assertIn("matches only how the volunteer wants to help", a.retrieval.reason)

    def test_match_level_is_relevance_times_feasibility(self):
        from brokerage.vocabulary import match_level_of
        table = {("strong", "excluded"): RELEVANT_INFEASIBLE,      # relevant but infeasible
                 ("strong", "needs_checking"): RELEVANT_UNCERTAIN,  # relevant but uncertain
                 ("weak", "confirmed"): WEAK_AND_FEASIBLE,         # feasible but weakly relevant
                 ("strong", "confirmed"): STRONG_AND_FEASIBLE,      # strongly relevant and feasible
                 ("none", "confirmed"): NOT_RELEVANT}               # feasible, but not relevant
        for (rel, feas), level in table.items():
            self.assertEqual(match_level_of(True, rel, feas), level, (rel, feas))
        self.assertEqual(match_level_of(False, "strong", None), NOT_RELEVANT)

    def test_relevance_and_feasibility_are_separate(self):
        a = broker(interpret(WITH_ENGLISH), CATALOGUE).by_id("conversation_partner")   # relevant, but 5 miles > 3
        self.assertEqual((a.relevance.level, a.feasibility.status), ("weak", "excluded"))
        self.assertIsNone(a.ranking)                     # infeasible roles are never ranked

    def test_fit_cannot_override_failure(self):
        a = broker(interpret(CASE_A + " " + CASE_B_UPDATE), CATALOGUE).by_id("digital_access_buddy")
        self.assertEqual(a.relevance.level, "strong")
        self.assertEqual(a.match_level, RELEVANT_INFEASIBLE)

    def test_supported_unsupported_conflict(self):
        a = self.r.by_id("digital_skills_facilitator")
        self.assertIn("digital_support", a.bridges)
        self.assertIn("one_to_one", a.missed)
        self.assertEqual(a.conflicts[0].found, "group")

    def test_at_most_three_and_no_padding(self):
        self.assertEqual(rec_ids(self.r)[0], "digital_access_buddy")
        self.assertLessEqual(len(self.r.recommended), 3)
        r = broker(interpret("I want to help with digital things on Sunday mornings."), CATALOGUE)
        self.assertEqual(r.recommended, [])

    def test_mode_preference_changes_order(self):
        base = "I'd like to help with digital support. Weekday evenings, in person within 3 miles."
        plain = broker(interpret(base + " Online is fine."), CATALOGUE)
        pref = broker(interpret(base + " I'd prefer to volunteer online."), CATALOGUE)
        self.assertEqual(rec_ids(pref)[0], "digital_access_buddy")
        self.assertEqual(plain.by_id("digital_access_buddy").relevance.level, "strong")
        self.assertEqual(pref.by_id("digital_skills_facilitator").relevance.level, "weak")


class FR8_FR9_FR10_Explanation(unittest.TestCase):
    def setUp(self):
        self.out = present(broker(interpret(CASE_A), CATALOGUE))
        self.recs = {r["id"]: r for r in self.out["recommendations"]}

    def test_strong_fit_headline_is_grounded(self):
        h = self.recs["digital_access_buddy"]["headline"]
        self.assertTrue(h.startswith("Strong fit because"))
        for quote in ("individually", "get online", "Wednesday evening, online"):
            self.assertIn(quote, h)

    def test_uncertainty_headline(self):
        r = self.recs["form_filling_volunteer"]
        self.assertEqual(r["confirmation"], "NEEDS CONFIRMATION")
        self.assertIn("does not record the distance", r["headline"])
        self.assertIn("3-mile limit", r["headline"])

    def test_derived_mode_is_not_asserted(self):
        h = self.recs["digital_skills_facilitator"]["headline"]
        self.assertNotIn("in person", h)  # record says only "1 mile"

    def test_coordinator_view_answers_what_to_do(self):
        c = self.recs["form_filling_volunteer"]["brief"]
        self.assertEqual(c["verdict"], "Needs confirmation before referral")
        self.assertTrue(c["actions"])
        self.assertTrue(c["checks"])
        c2 = self.recs["digital_skills_facilitator"]["brief"]
        self.assertTrue(c2["conflicts"])
        self.assertEqual(c2["verdict"], "Discuss the preference conflict with the volunteer before referral")

    def test_statuses(self):
        self.assertEqual({r["confirmation"] for r in self.out["recommendations"]},
                         {"CONFIRMED", "NEEDS CONFIRMATION"})
        self.assertTrue(all(e["status"] == "EXCLUDED" for e in self.out["excluded"]))


class FR11_FR12_Simulation(unittest.TestCase):
    def test_case_a_to_b_recalculates(self):
        s = Session(CATALOGUE)
        a = s.describe(CASE_A)
        b = s.describe(CASE_B_UPDATE)
        self.assertEqual(rec_ids(a.result)[0], "digital_access_buddy")
        self.assertIn("digital_access_buddy", b.changes["recommendations"]["left"])
        moved = next(r for r in b.changes["roles"] if r["id"] == "digital_access_buddy")
        self.assertEqual(moved["caused_by"], ["online"])
        for x in b.result.recommended:
            self.assertNotEqual(x.opportunity.mode, "online")

    def test_verification_resolves_unknown(self):
        s = run_scenario(SCENARIOS["ranking_change"])
        verify = s.steps[2]
        self.assertEqual(verify.result.by_id("youth_reading_mentor").feasibility.status, CONFIRMED)
        moved = next(r for r in verify.changes["roles"] if r["id"] == "youth_reading_mentor")
        self.assertEqual(moved["caused_by"], ["credential.safeguarding_clearance"])

    def test_policy_trade_off(self):
        s = Session(CATALOGUE)
        s.describe(CASE_A)
        s.describe(CASE_B_UPDATE)
        self.assertEqual(rec_ids(s.current.result)[0], "digital_skills_facilitator")
        self.assertEqual(rec_ids(s.set_policy("fit_first").result)[0], "form_filling_volunteer")

    def test_trace_has_every_stage(self):
        t = present(broker(interpret(CASE_A), CATALOGUE))["trace"]
        for stage in ("input", "interpretation", "retrieval", "feasibility", "fit",
                      "uncertainty", "ranking", "explanation", "decision_support"):
            self.assertIn(stage, t)

    def test_deterministic(self):
        one = json.dumps(run_scenario(SCENARIOS["ranking_change"]).to_dict(), sort_keys=True)
        two = json.dumps(run_scenario(SCENARIOS["ranking_change"]).to_dict(), sort_keys=True)
        self.assertEqual(one, two)


class FR13_Baseline(unittest.TestCase):
    def test_keyword_search_ignores_negation_and_feasibility(self):
        r = broker(interpret(CASE_B_UPDATE, prior=interpret(CASE_A)), CATALOGUE)
        cmp = compare_with_brokerage(r, CATALOGUE)
        kw = {k["id"]: k for k in cmp["keyword_results"]}
        self.assertIn("digital_access_buddy", kw)                     # still shown by keyword
        self.assertEqual(kw["digital_access_buddy"]["brokerage_match_level"], RELEVANT_INFEASIBLE)

    def test_keyword_misses_different_wording(self):
        statement = "I'd like to help people with technology. Weekday evenings, online is fine."
        self.assertNotIn("digital_skills_facilitator",
                         [k["id"] for k in keyword_search(statement, CATALOGUE)])
        r = broker(interpret(statement), CATALOGUE)
        self.assertIn("digital_skills_facilitator", rec_ids(r) + [a.opportunity.id
                                                                  for a in r.also_viable])


if __name__ == "__main__":
    unittest.main()
