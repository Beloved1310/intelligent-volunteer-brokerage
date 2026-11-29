#!/usr/bin/env python3
"""Compute the stored embeddings for the held-out evaluation set (decision 01). Run once, offline.

    python3 -m venv .embedenv && .embedenv/bin/pip install "fastembed==0.4.2"
    .embedenv/bin/python scripts/embed_heldout.py

The app never runs a model: it reads data/heldout/embeddings.json. Rerun this after changing
data/heldout/volunteers.json or data/heldout/opportunities.json; a test fails until you do.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brokerage.catalogue import JsonCatalogue  # noqa: E402
from brokerage.embeddings import DEFAULT_VECTORS, listing_text, text_key  # noqa: E402

MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def main():
    from fastembed import TextEmbedding   # only this script needs it

    statements = json.loads((ROOT / "data/heldout/volunteers.json").read_text(encoding="utf-8"))["statements"]
    listings = JsonCatalogue(ROOT / "data/heldout/opportunities.json").load()
    texts = [s["text"] for s in statements] + [listing_text(o) for o in listings]
    vectors = list(TextEmbedding(MODEL).embed(texts))
    out = {
        "_about": ("Sentence embeddings for the held-out set, computed once offline by scripts/embed_heldout.py. "
                   "Keyed by the SHA-256 of each text, so an edited text no longer matches and a test fails."),
        "model": MODEL,
        "dimensions": len(vectors[0]),
        "vectors": {text_key(t): [round(float(x), 5) for x in v] for t, v in zip(texts, vectors)},
    }
    DEFAULT_VECTORS.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {len(texts)} vectors of {out['dimensions']} dimensions to {DEFAULT_VECTORS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
