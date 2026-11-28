"""Retrieval layer: propose plausible candidates. Proposes; never decides (FR4, NFR4, NFR9).

A Retriever is anything with retrieve(catalogue, profile) -> List[Retrieval].
It may use any method to decide which opportunities are worth checking, and it
records why. It cannot make an opportunity feasible or recommended:
- every proposed candidate still goes through the deterministic hard checks;
- a candidate is only recommended if the concept-based fit finds evidence that
  it supports a stated preference (otherwise it is "proposed without evidence").

Today: ConceptRetriever, which is transparent and concept-based. An opportunity is
proposed when it shares an activity concept with what the volunteer asked for,
whatever words each side used.

Later: an embedding or semantic retriever can implement the same method (for
example, propose the opportunities whose text is closest to the statement, with
the similarity as its reason) without any change to feasibility, ranking,
explanation or the interface.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol

from .knowledge import DEFAULT_MAP, ConceptMap, label
from .model import Opportunity, VolunteerProfile


@dataclass
class Retrieval:
    opportunity: Opportunity
    concepts: Dict[str, List[str]]   # activity concepts derived from the record (for fit/explanations)
    shared: List[str]                # activity concepts the volunteer also asked for
    candidate: bool                  # proposed for checking?
    reason: str                      # why, in words
    method: str = "concept"          # which retriever proposed it


class Retriever(Protocol):
    name: str

    def retrieve(self, catalogue: List[Opportunity], vol: VolunteerProfile) -> List[Retrieval]:
        ...


class ConceptRetriever:
    """Proposes opportunities that share an activity concept with the volunteer's wishes.

    Delivery-mode preferences ("I'd prefer online") never propose a role on their
    own: mode is not an activity, so they affect ranking only.
    """
    name = "concept"

    def __init__(self, cmap: Optional[ConceptMap] = None):
        self.cmap = cmap or DEFAULT_MAP

    def retrieve(self, catalogue: List[Opportunity], vol: VolunteerProfile) -> List[Retrieval]:
        wanted = [c for c in vol.preferences if self.cmap.is_activity(c)]
        out = []
        for opp in catalogue:
            concepts = self.cmap.opportunity_concepts(opp)
            shared = [c for c in wanted if c in concepts]
            if shared:
                reason = "Shares " + ", ".join(
                    f"{label(c)} (\"{vol.preferences[c].evidence[0].quote}\" ~ "
                    f"\"{concepts[c][0]}\")" for c in shared) + "."
            elif not wanted:
                reason = "The volunteer has not yet said what kind of activity they would like."
            else:
                about = ", ".join(label(c) for c in concepts) or "nothing the concept map recognises"
                reason = (f"Not put forward: the role is about {about}, which the volunteer did "
                          f"not ask for.")
            out.append(Retrieval(opp, concepts, shared, bool(shared), reason, self.name))
        return out


def retrieve(catalogue: List[Opportunity], vol: VolunteerProfile,
             retriever: Optional[Retriever] = None) -> List[Retrieval]:
    return (retriever or ConceptRetriever()).retrieve(catalogue, vol)
