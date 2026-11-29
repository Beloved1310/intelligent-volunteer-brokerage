"""Embedding retrieval: a language model suggests, the rules decide (decision 01).

The vectors were computed once, offline, by scripts/embed_heldout.py with a small open
sentence-embedding model. They are stored as data in data/heldout/embeddings.json, so the
app needs no model, no internet and no library beyond the standard one: it only compares
stored vectors.

EmbeddingRetriever implements the same Retriever protocol as ConceptRetriever. It only
*proposes* roles. Every proposal still goes through the deterministic checks, and a role is
recommended only if the concept map finds evidence of fit. A suggestion with no such evidence
is shown as a suggestion for a person to confirm, never as a recommendation.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .concepts import DEFAULT_MAP, ConceptMap
from .domain import Opportunity, Retrieval, VolunteerNeeds
from .paths import DATA

DEFAULT_VECTORS = DATA / "heldout" / "embeddings.json"

# Chosen before any result was seen, and not tuned on the held-out set: a retriever proposes as
# many roles as the broker can recommend (three).
TOP_K = 3


def text_key(text: str) -> str:
    """A stable key for a text: its SHA-256, after collapsing whitespace."""
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()


def listing_text(opp: Opportunity) -> str:
    """What the model reads for a listing: its title and record text, each sentence once."""
    seen: List[str] = []
    for part in (opp.title + ".", opp.record.get("involves", ""), opp.record.get("when_where", "")):
        for sentence in part.replace("..", ".").split(". "):
            sentence = sentence.strip().rstrip(".")
            if sentence and sentence not in seen:
                seen.append(sentence)
    return ". ".join(seen) + "."


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class StoredEmbeddings:
    """Vectors computed offline, looked up by the exact text they were computed from."""

    def __init__(self, path: Path = DEFAULT_VECTORS):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.model: str = data["model"]
        self.dimensions: int = data["dimensions"]
        self.vectors: Dict[str, List[float]] = data["vectors"]

    def vector(self, text: str) -> List[float]:
        key = text_key(text)
        if key not in self.vectors:
            raise KeyError("No stored embedding for this text. Embeddings are computed offline; run "
                           "scripts/embed_heldout.py after changing data/heldout/.")
        return self.vectors[key]

    def has(self, text: str) -> bool:
        return text_key(text) in self.vectors


class EmbeddingRetriever:
    """Proposes the TOP_K roles whose listing is closest in meaning to what the volunteer said."""
    name = "embedding"

    def __init__(self, store: Optional[StoredEmbeddings] = None, cmap: Optional[ConceptMap] = None,
                 top_k: int = TOP_K):
        self.store = store or StoredEmbeddings()
        self.cmap = cmap or DEFAULT_MAP
        self.top_k = top_k

    def similarities(self, catalogue: List[Opportunity], vol: VolunteerNeeds) -> Dict[str, float]:
        said = self.store.vector(" ".join(vol.statements))
        return {o.id: cosine(said, self.store.vector(listing_text(o))) for o in catalogue}

    def retrieve(self, catalogue: List[Opportunity], vol: VolunteerNeeds) -> List[Retrieval]:
        sims = self.similarities(catalogue, vol)
        ranked = sorted(catalogue, key=lambda o: (-sims[o.id], o.title))
        proposed = {o.id: i for i, o in enumerate(ranked[: self.top_k], start=1)}
        out = []
        for opp in catalogue:
            # The concept map still runs: it is what supplies evidence of fit for the later stages.
            concepts = self.cmap.opportunity_concepts(opp)
            shared = [c for c in vol.preferences if self.cmap.is_activity(c) and c in concepts]
            if opp.id in proposed:
                reason = (f"Suggested by the model: closest in meaning (similarity {sims[opp.id]:.2f}, "
                          f"{proposed[opp.id]} of {len(catalogue)}).")
            else:
                reason = f"Not suggested: similarity {sims[opp.id]:.2f}, outside the closest {self.top_k}."
            out.append(Retrieval(opp, concepts, shared, opp.id in proposed, reason, self.name))
        return out
