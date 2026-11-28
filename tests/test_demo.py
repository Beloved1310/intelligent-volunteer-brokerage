"""The demonstration page's words (data/demo_guide.json) and its live examples. Run with:
    python -m unittest discover tests -v
"""
import json
import re
import unittest
from pathlib import Path

from brokerage import BrokerageService, Session, load_catalogue
from brokerage.cases import load_case

ROOT = Path(__file__).resolve().parent.parent
GUIDE = BrokerageService.guide()
CATALOGUE = load_catalogue()
TITLES = [o.title for o in CATALOGUE]


# The framing the brief requires (D-65, D-87), shared with frontend/scripts/browser-check.mjs.
# Exact phrases on purpose: a change to data/required_framing.json is a decision, not a copy edit.
REQUIRED_FRAMING = {k: v for k, v in json.loads(
    (ROOT / "data" / "required_framing.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}


def framing_problems(idea):
    return [f"{field}: missing {phrase!r}" for field, phrases in REQUIRED_FRAMING.items()
            for phrase in phrases if phrase not in idea.get(field, "")]


DECISIONS = ROOT / "docs" / "decisions"


def core_decision_refs():
    """Every earlier entry number (D-n) some core decision file says it brings together."""
    refs = set()
    for path in DECISIONS.glob("[0-9][0-9]-*.md"):
        line = next((l for l in path.read_text(encoding="utf-8").splitlines() if l.startswith("**Status:**")), "")
        refs |= set(re.findall(r"D-\d+", line))
    return refs


class Guide(unittest.TestCase):
    def test_follows_the_brief_sequence(self):
        """The brief's eight sections are all still here, in its order. Since D-88 and D-89 they sit
        under one heading per audience: the volunteer's journey (numbered), coordinators, and the
        people the prototype is shown to."""
        self.assertEqual([s["id"] for s in GUIDE["sections"]],
                         ["idea", "input", "understood", "checked", "recommendations", "change",
                          "limits", "coordinator"])
        journey = [s for s in GUIDE["sections"] if "number" in s]
        self.assertEqual([s["id"] for s in journey], ["input", "understood", "checked", "recommendations", "change"])
        self.assertEqual([s["number"] for s in journey], list(range(1, 6)))
        headings = {s["id"]: s.get("heading") for s in GUIDE["sections"] if "number" not in s}
        self.assertEqual(headings, {"idea": "About this prototype", "limits": "About this prototype",
                                    "coordinator": "For coordinators"})

    def test_the_idea_is_framed_honestly(self):
        self.assertEqual(framing_problems(GUIDE["idea"]), [])

    def test_the_home_page_shows_every_required_field(self):
        """The words must reach the page, not only the data file. The browser check confirms they are visible."""
        home = (ROOT / "frontend" / "src" / "app" / "page.tsx").read_text(encoding="utf-8")
        self.assertTrue(re.search(r"<IdeaView\s*/>", home), "the home page no longer shows the idea")
        view = (ROOT / "frontend" / "src" / "features" / "idea" / "IdeaView.tsx").read_text(encoding="utf-8")
        for field in REQUIRED_FRAMING:
            self.assertTrue(re.search(r"\{\s*idea\." + field + r"\s*\}", view), f"IdeaView no longer renders idea.{field}")

    def test_weaker_framing_is_caught(self):
        """Each of these was once proposed or shipped; every one must fail."""
        weaker = {
            "caveat without the 'not every volunteer' claim":
                {"caveat": "This is one person's experience. The roles and volunteer cases come from the KTP exercise brief."},
            "caveat that drops where the cases came from":
                {"caveat": "This is one person's experience, not a claim that every volunteer feels the same."},
            "caveat that calls it a KTP brief, not an exercise":
                {"caveat": "This is one person's experience, not a claim that every volunteer feels the same. "
                           "The roles and volunteer cases come from the KTP brief."},
            "principle without the relevance contrast":
                {"principle": "Recommend roles that fit and are practical. Show what still needs checking."},
            "principle that no longer says what is uncertain":
                {"principle": "Don't just recommend what sounds relevant. Recommend what is worth pursuing."},
            "personal story with its origin removed":
                {"personal": "I wanted to use my technology and teaching skills as a volunteer."},
        }
        for name, change in weaker.items():
            self.assertTrue(framing_problems({**GUIDE["idea"], **change}), f"not caught: {name}")

    def test_design_decisions_and_their_log_entries(self):
        """Every decision the demonstration cites is covered by a core decision file."""
        covered = core_decision_refs()
        for d in GUIDE["design_decisions"]:
            for ref in d["refs"]:
                self.assertIn(ref, covered, f"{d['id']} cites {ref}, which no core decision lists")

    def test_core_decisions_are_indexed(self):
        index = (DECISIONS / "README.md").read_text(encoding="utf-8")
        core = sorted(DECISIONS.glob("[0-9][0-9]-*.md"))
        self.assertTrue(core, "no core decision files")
        for path in core:
            self.assertIn(f"]({path.name})", index, f"{path.name} is not in the index")
        self.assertFalse((DECISIONS / "history.md").exists(), "the entry-by-entry log was retired")

    def test_every_decision_number_in_the_code_leads_somewhere(self):
        """A D-number in a comment, test or data file must be listed by a core file, so it never dangles."""
        covered = core_decision_refs()
        skip = {"node_modules", ".next", ".next-dev", "out", ".git", "decisions"}
        for path in ROOT.rglob("*"):
            if path.suffix not in {".py", ".ts", ".tsx", ".mjs", ".json", ".md", ".css", ".sh"}:
                continue
            if skip & set(path.relative_to(ROOT).parts) or not path.is_file():
                continue
            for ref in set(re.findall(r"\bD-\d+\b", path.read_text(encoding="utf-8", errors="ignore"))):
                self.assertIn(ref, covered, f"{path.relative_to(ROOT)} cites {ref}, which no core decision lists")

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
