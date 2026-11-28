"""Stage: explanation. Turns a MatchEvaluation into an evidence-based Explanation.

Every sentence is assembled from three things only: concept bridges (quoting
both the volunteer's and the listing's actual words), check details, and
attributes the record states. A derived listing attribute is never stated as
if the provider said it (NFR2); for example, a role whose record gives only
"1 mile" is described as "1 mile away", not "in person".
"""
from __future__ import annotations

from .domain import (DAY_NAMES, DERIVED, FEASIBILITY_LABELS, FIT_LABELS, MATCH_LABELS,
                     STATUS_LABELS, RELEVANT_UNCERTAIN,
                     STRONG_AND_FEASIBLE, WEAK_AND_FEASIBLE, Explanation, MatchEvaluation,
                     Opportunity, format_miles)
from .knowledge import label

VOLUNTEER_HEADINGS = {STRONG_AND_FEASIBLE: "A strong match for you",
                      WEAK_AND_FEASIBLE: "A possible match",
                      RELEVANT_UNCERTAIN: "A possible match: we need to check something first"}
_PLAIN_CHECKS = {"availability": "the session time", "mode": "whether it is online or in person",
                 "distance": "how far away it is", "exclusions": "what the role involves"}


def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


def when_where(opp: Opportunity) -> str:
    """When and where, using only what the record says (derived mode is not asserted)."""
    when = (f"{DAY_NAMES.get(opp.day, opp.day)} {opp.period}" if opp.day and opp.period
            else "time not recorded")
    mode = opp.attr("mode")
    if mode.value == "online":
        return f"{when}, online"
    if opp.distance_miles is not None:
        place = f"{format_miles(opp.distance_miles)} away"
        return f"{when}, {place}" if mode.provenance == DERIVED else f"{when}, in person, {place}"
    if mode.value == "in_person":
        return f"{when}, in person (distance not recorded)"
    return f"{when} (online or in person not recorded)"


def headline(e: MatchEvaluation) -> str:
    support = " and ".join(f"\"{b.listing_says}\" ({label(b.concept)})" for b in e.bridges.values())
    where = when_where(e.opportunity)
    if e.match_level == STRONG_AND_FEASIBLE:
        return f"Strong fit because the listing says {support}, and it takes place {where}."
    if e.match_level == WEAK_AND_FEASIBLE:
        lacking = " or ".join(label(m) for m in e.missed)
        return (f"Weaker but viable fit: the listing says {support}, but does not offer "
                f"{lacking}. It takes place {where}.")
    if e.match_level == RELEVANT_UNCERTAIN:
        first = e.unknowns[0]
        more = len(e.unknowns) - 1
        tail = f" ({more} more check{'s' if more > 1 else ''} below)" if more else ""
        return (f"Relevant match (the listing says {support}), but {_lower_first(first.detail)} "
                f"Coordinator should {_lower_first(first.action)}{tail}")
    return MATCH_LABELS[e.match_level]


def evidence_sentence(e: MatchEvaluation) -> str:
    """One short sentence: the listing's own words, then when and where. Nothing else."""
    quoted = " and ".join(f"\"{b.listing_says}\" ({label(b.concept)})" for b in e.bridges.values())
    out = f"The listing says {quoted}. {when_where(e.opportunity)[:1].upper()}{when_where(e.opportunity)[1:]}."
    if e.missed:
        out += " It does not mention " + " or ".join(label(m) for m in e.missed) + "."
    return out


def _plain_check(e: MatchEvaluation, name: str) -> str:
    if name == "eligibility":
        return f"the role's requirement ({_lower_first(e.opportunity.record.get('requirement', ''))})"
    return _PLAIN_CHECKS.get(name, name)


def explain(e: MatchEvaluation) -> Explanation:
    why = []
    for b in e.bridges.values():
        if not b.from_words:
            why.append(f"You asked for {label(b.concept)}; the listing says \"{b.listing_says}\".")
        elif b.volunteer_said.lower() == b.listing_says.lower():
            why.append(f"You asked for {label(b.concept)} (\"{b.volunteer_said}\"), and the "
                       f"listing says the same.")
        else:
            why.append(f"You said \"{b.volunteer_said}\"; the listing says \"{b.listing_says}\". "
                       f"Both mean {label(b.concept)}.")
    if e.missed:
        why.append("It does not offer " + " or ".join(label(m) for m in e.missed) + ".")
    pending = list(dict.fromkeys(_plain_check(e, c.name) for c in e.unknowns))
    next_step = ("A coordinator will be in touch to arrange this." if not pending else
                 "Before you start, a coordinator will check " + " and ".join(pending) + ".")
    return Explanation(headline=headline(e), match_label=MATCH_LABELS[e.match_level],
                       confirmation=FEASIBILITY_LABELS[e.feasibility.status],
                       fit_label=FIT_LABELS[e.relevance.level],
                       status_label=STATUS_LABELS[e.feasibility.status],
                       evidence=evidence_sentence(e), why=why,
                       when_where=when_where(e.opportunity), next_step=next_step,
                       volunteer_heading=VOLUNTEER_HEADINGS.get(e.match_level, ""))
