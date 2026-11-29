"""Find roles to check; feasibility and ranking decide what can be recommended."""
from __future__ import annotations

from typing import List, Optional, Protocol

from .domain import Opportunity, Retrieval, VolunteerNeeds
from .concepts import DEFAULT_MAP, ConceptMap, label


class Retriever(Protocol):
    name: str

    def retrieve(self, catalogue: List[Opportunity], vol: VolunteerNeeds) -> List[Retrieval]:
        ...


class ConceptRetriever:
    """Propose roles that share an activity concept with the volunteer's preferences."""
    name = "concept"

    def __init__(self, cmap: Optional[ConceptMap] = None):
        self.cmap = cmap or DEFAULT_MAP

    def retrieve(self, catalogue: List[Opportunity], vol: VolunteerNeeds) -> List[Retrieval]:
        wanted = [c for c in vol.preferences if self.cmap.is_activity(c)]
        # The minimum bar starts here: if the volunteer named the work they want, a role is put
        # forward only for sharing that work, not for sharing how it is done or who it is for.
        work = [c for c in wanted if self.cmap.names_the_work(c)]
        out = []
        for opp in catalogue:
            concepts = self.cmap.opportunity_concepts(opp)
            shared = [c for c in (work or wanted) if c in concepts]
            how_only = [c for c in wanted if c in concepts] if work and not shared else []
            if shared:
                reason = "Shares " + ", ".join(
                    f"{label(c)} (\"{vol.preferences[c].evidence[0].quote}\" ~ "
                    f"\"{concepts[c][0]}\")" for c in shared) + "."
            elif not wanted:
                reason = "The volunteer has not yet said what kind of activity they would like."
            elif how_only:
                reason = (f"Not put forward: it matches only how the volunteer wants to help "
                          f"({', '.join(label(c) for c in how_only)}), not the work they asked for.")
            else:
                about = ", ".join(label(c) for c in concepts) or "nothing the concept map recognises"
                reason = (f"Not put forward: the role is about {about}, which the volunteer did "
                          f"not ask for.")
            out.append(Retrieval(opp, concepts, shared, bool(shared), reason, self.name))
        return out


def retrieve(catalogue: List[Opportunity], vol: VolunteerNeeds,
             retriever: Optional[Retriever] = None) -> List[Retrieval]:
    return (retriever or ConceptRetriever()).retrieve(catalogue, vol)
