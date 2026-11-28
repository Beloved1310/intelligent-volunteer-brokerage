"""Stage 4: plausible retrieval. Produces CANDIDATES, not recommendations (FR4).

An opportunity is a candidate when it shares at least one activity concept with
what the volunteer asked for, whatever words each side used. Matching runs on
the concept map with stem-based phrase matching (knowledge.find_concepts), so
"help people individually with technology" reaches "support adults
individually to get online". Every candidate then goes through the hard
feasibility checks; nothing is recommended at this stage.

Delivery-mode preferences ("I'd prefer online") never make a role a candidate on
their own. They affect ranking only, because mode is not an activity.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .knowledge import is_activity, label, opportunity_concepts
from .model import Opportunity, VolunteerProfile


@dataclass
class Retrieval:
    opportunity: Opportunity
    concepts: Dict[str, List[str]]   # derived from the record's activity text
    shared: List[str]                # activity concepts the volunteer also asked for
    reason: str


def retrieve(catalogue: List[Opportunity], vol: VolunteerProfile) -> List[Retrieval]:
    wanted = [c for c in vol.preferences if is_activity(c)]
    out = []
    for opp in catalogue:
        concepts = opportunity_concepts(opp)
        shared = [c for c in wanted if c in concepts]
        if shared:
            reason = "Shares " + ", ".join(
                f"{label(c)} (\"{vol.preferences[c].evidence[0].quote}\" ~ \"{concepts[c][0]}\")"
                for c in shared) + "."
        elif not wanted:
            reason = "The volunteer has not yet said what kind of activity they would like."
        else:
            about = ", ".join(label(c) for c in concepts) or "nothing the concept map recognises"
            reason = f"Not put forward: the role is about {about}, which the volunteer did not ask for."
        out.append(Retrieval(opp, concepts, shared, reason))
    return out
