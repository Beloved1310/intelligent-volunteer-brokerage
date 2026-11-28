"""The demonstration page's words (data/demo_guide.json) and its live examples. Run with:
    python -m unittest discover tests -v
"""
import re
import unittest
from pathlib import Path

from brokerage import BrokerageService, Session, load_catalogue
from brokerage.cases import load_case

ROOT = Path(__file__).resolve().parent.parent
GUIDE = BrokerageService.guide()
CATALOGUE = load_catalogue()
TITLES = [o.title for o in CATALOGUE]


class Guide(unittest.TestCase):
    def test_follows_the_brief_sequence(self):
        self.assertEqual([s["id"] for s in GUIDE["sections"]],
                         ["idea", "input", "understood", "checked", "recommendations",
                          "coordinator", "change", "limits"])
        self.assertEqual([s["number"] for s in GUIDE["sections"]], list(range(1, 9)))

    def test_the_idea_is_framed_honestly(self):
        idea = GUIDE["idea"]
        self.assertIn("After moving to the UK", idea["personal"])
        self.assertIn("not a claim that every volunteer", idea["caveat"])
        self.assertIn("KTP exercise brief", idea["caveat"])
        self.assertIn("what remains uncertain", idea["principle"])

    def test_design_decisions_and_their_log_entries(self):
        log = (ROOT / "docs" / "DECISIONS.md").read_text(encoding="utf-8")
        for d in GUIDE["design_decisions"]:
            for ref in d["refs"]:
                self.assertRegex(log, rf"### {ref} · ", ref)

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
                [d["rule"] for d in GUIDE["design_decisions"]]
        for t in texts:
            for title in TITLES:
                self.assertNotIn(title, t)


class LiveExamples(unittest.TestCase):
    def setUp(self):
        s = Session(CATALOGUE)
        self.out = s.describe(load_case("A")["statement"]).to_dict("panel")["output"]

    def test_one_live_example_set_per_decision(self):
        self.assertEqual(set(self.out["design_examples"]), {d["id"] for d in GUIDE["design_decisions"]})

    def test_examples_come_from_this_run(self):
        ex = self.out["design_examples"]
        self.assertTrue(any("Conversation partner" in x and "not possible" in x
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
