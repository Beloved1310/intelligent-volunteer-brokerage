"""The held-out comparison (decision 01): models suggest, rules decide, on text the concept map was not
built from. Each test protects one promise the comparison page makes.
Run with:
    python -m unittest discover tests -v
"""
import json
import unittest
from pathlib import Path

from brokerage.catalogue import JsonCatalogue
from brokerage.embeddings import TOP_K, EmbeddingRetriever, StoredEmbeddings, listing_text, text_key
from brokerage.heldout import FAILED_CHECK, NO_EVIDENCE, RECOMMENDED, compare
from brokerage.interpret import interpret

ROOT = Path(__file__).resolve().parent.parent
HELDOUT = ROOT / "data" / "heldout"
STATEMENTS = json.loads((HELDOUT / "volunteers.json").read_text(encoding="utf-8"))["statements"]
KEY = json.loads((HELDOUT / "answer_key.json").read_text(encoding="utf-8"))["relevant"]
LISTINGS = JsonCatalogue(HELDOUT / "opportunities.json").load()
RESULT = compare()


def proposals(method):
    for row in RESULT["rows"]:
        for p in row["methods"][method]["proposed"]:
            yield row, p


class TheDataIsHeldOut(unittest.TestCase):
    def test_held_out_listings_are_not_in_the_original_catalogue(self):
        original = json.loads((ROOT / "data" / "opportunities.json").read_text(encoding="utf-8"))["opportunities"]
        self.assertFalse({o.id for o in LISTINGS} & {o["id"] for o in original})
        self.assertFalse({o.title for o in LISTINGS} & {o["title"] for o in original})

    def test_statements_carry_no_labels(self):
        """The answer key lives in its own file, so nothing in the inputs hints at the answer."""
        for s in STATEMENTS:
            self.assertEqual(set(s), {"id", "text"})

    def test_the_answer_key_covers_every_statement_with_real_roles(self):
        self.assertEqual(set(KEY), {s["id"] for s in STATEMENTS})
        ids = {o.id for o in LISTINGS}
        for sid, roles in KEY.items():
            self.assertTrue(roles, sid)
            self.assertLessEqual(set(roles), ids, sid)


class WhoWroteWhat(unittest.TestCase):
    """A panellist will ask who wrote the test data and who marked it. The answer is recorded beside the
    data, and the comparison (and so the page) says it."""

    def test_the_statements_say_who_wrote_them(self):
        written = json.loads((HELDOUT / "volunteers.json").read_text(encoding="utf-8"))["provenance"]
        self.assertTrue(written["written_by"] and written["how"])

    def test_the_answer_key_says_who_drafted_and_who_reviewed_it(self):
        key = json.loads((HELDOUT / "answer_key.json").read_text(encoding="utf-8"))["provenance"]
        for field in ("drafted_by", "reviewed_by", "reviewed_on", "changes_at_review", "limitation"):
            self.assertTrue(key.get(field), field)
        self.assertIn("AI", key["drafted_by"])          # the assistant drafted it: never hidden

    def test_the_page_states_it(self):
        p = RESULT["provenance"]
        self.assertIn("project owner", p["statements"])
        self.assertIn("drafted by the AI assistant", p["answer_key"])
        self.assertIn("reviewed row by row", p["answer_key"])
        self.assertTrue(p["reviewed"])
        self.assertIn("not independent", p["limitation"])


class StoredVectorsMatchTheText(unittest.TestCase):
    def test_every_held_out_text_has_its_vector(self):
        """Edit a statement or listing without rerunning scripts/embed_heldout.py and this fails."""
        store = StoredEmbeddings()
        texts = [s["text"] for s in STATEMENTS] + [listing_text(o) for o in LISTINGS]
        for t in texts:
            self.assertTrue(store.has(t), f"no stored vector for: {t[:60]}")
            self.assertEqual(len(store.vector(t)), store.dimensions)
        self.assertEqual(set(store.vectors), {text_key(t) for t in texts}, "stale vectors left behind")

    def test_unknown_text_fails_loudly(self):
        with self.assertRaises(KeyError):
            EmbeddingRetriever().retrieve(LISTINGS, interpret("Something nobody embedded."))


class ModelsSuggestRulesDecide(unittest.TestCase):
    def test_the_model_proposes_at_most_top_k(self):
        for row in RESULT["rows"]:
            self.assertLessEqual(len(row["methods"]["embedding"]["proposed"]), TOP_K, row["id"])

    def test_no_model_suggestion_is_recommended_without_rule_evidence(self):
        """The core promise: a recommendation always rests on evidence the rules recognise.
        A suggestion with no evidence may be stopped by a check first, but it is never offered."""
        for row, p in proposals("embedding"):
            if p["outcome"] == RECOMMENDED:
                self.assertTrue(p["evidence"], f"{row['id']}: {p['title']} recommended on similarity alone")
            if not p["evidence"]:
                self.assertIn(p["outcome"], (NO_EVIDENCE, FAILED_CHECK), f"{row['id']}: {p['title']}")

    def test_wrong_proposals_are_accounted_for(self):
        """Every wrong proposal ends as stopped by a check, held back for lack of evidence,
        ranked lower, or wrongly recommended, and the summary counts match the rows."""
        for m in ("concept", "embedding"):
            counted = {FAILED_CHECK: 0, NO_EVIDENCE: 0, RECOMMENDED: 0}
            for _, p in proposals(m):
                if not p["relevant"] and p["outcome"] in counted:
                    counted[p["outcome"]] += 1
            s = RESULT["summary"][m]
            self.assertEqual((s[FAILED_CHECK], s[NO_EVIDENCE], s["wrong_recommended"]),
                             (counted[FAILED_CHECK], counted[NO_EVIDENCE], counted[RECOMMENDED]), m)


    def test_the_finding_is_written_from_the_counts(self):
        """Every wrong recommendation has a stated cause, and the headline's numbers are the summary's."""
        for m in ("concept", "embedding"):
            s = RESULT["summary"][m]
            self.assertEqual(sum(s["causes"].values()), s["wrong_recommended"], m)
            for _, p in proposals(m):
                wrong = p["outcome"] == RECOMMENDED and not p["relevant"]
                self.assertEqual(bool(p["why_wrong"]), wrong, p["title"])
        held = RESULT["summary"]["embedding"][NO_EVIDENCE]
        wrong = sum(x["wrong_recommended"] for x in RESULT["summary"].values())
        self.assertIn(f"held back all {held}", RESULT["finding"])
        expected = ("no wrong role was" if wrong == 0 else
                    f"{wrong} wrong {'role was' if wrong == 1 else 'roles were'}")
        self.assertIn(expected, RESULT["finding"])
        self.assertNotIn(" 0 wrong", RESULT["finding"])

    def test_numbers_are_recomputed_from_the_rows(self):
        for m in ("concept", "embedding"):
            relevant = sum(len(KEY[r["id"]]) for r in RESULT["rows"])
            found = sum(1 for _, p in proposals(m) if p["relevant"])
            self.assertEqual(RESULT["summary"][m]["recall"], round(found / relevant, 2), m)

    def test_it_is_deterministic(self):
        compare.cache_clear()
        self.assertEqual(compare(), RESULT)


if __name__ == "__main__":
    unittest.main()
