"""Behind the scenes, for the panel: evidence layers, the decision trace, one listing's record, and live
examples of each design decision."""
from __future__ import annotations

from typing import Dict, List

from .concepts import concept_kind, label, opportunity_concepts
from .decision_support import DECISION_NOTE
from .domain import (CORRECTED, DERIVED, FAIL, FEASIBILITY_LABELS, INFERRED, LAYERS, MATCH_LABELS, PASS,
                     RECORD, RELEVANT_UNCERTAIN, UNKNOWN, BrokerageResult, evidence_kind, fit_text,
                     Opportunity, to_jsonable)
from .heard import heard_view, interpretation_view
from .ranking import POLICIES, TIE_BREAKS
from .wording import FIELD_LABELS, value_text


def opportunity_view(opp: Opportunity) -> Dict:
    return {
        "id": opp.id, "title": opp.title, "record": opp.record,
        "attributes": [{"name": k, "value": to_jsonable(a.value), "provenance": a.provenance,
                        "kind": evidence_kind(a.provenance), "quote": a.quote, "note": a.note}
                       for k, a in opp.attributes.items()],
        "derived_concepts": [{"concept": c, "label": label(c), "phrases": ph,
                              "provenance": DERIVED, "kind": "derived"}
                             for c, ph in opportunity_concepts(opp).items()],
    }


def layers_view(result: BrokerageResult) -> Dict:
    """The four information layers, side by side and never mixed."""
    vol = result.needs
    said = [{"quote": e.quote, "context": e.context}
            for r in list(vol.requirements.values()) + list(vol.credentials.values())
            for e in r.evidence if r.source != CORRECTED]
    said += [{"quote": e.quote, "context": e.context}
             for p in list(vol.preferences.values()) + list(vol.avoid.values()) for e in p.evidence
             if p.source != CORRECTED]
    interpreted = interpretation_view(vol, include_statements=False)
    record, derived = [], []
    for e in result.evaluations:
        o = e.opportunity
        record.append({"title": o.title, "record": o.record,
                       "transcribed": {k: to_jsonable(a.value) for k, a in o.attributes.items()
                                       if a.provenance == RECORD}})
        derived.append({"title": o.title,
                        "attributes": {k: {"value": to_jsonable(a.value), "from": a.quote,
                                           "note": a.note}
                                       for k, a in o.attributes.items() if a.provenance == DERIVED},
                        "concepts": {label(c): ph for c, ph in e.concepts.items()},
                        "concept_kinds": {label(c): concept_kind(c) for c in e.concepts}})
    return {"labels": LAYERS, "said": {"statements": vol.statements, "quotes": said},
            "interpreted": interpreted, "record": record, "derived": derived}


def trace(result: BrokerageResult) -> Dict:
    evs = result.evaluations
    cands = [e for e in evs if e.candidate]
    return {
        "input": result.needs.statements,
        "interpretation": interpretation_view(result.needs),
        "retrieval": [{"id": e.opportunity.id, "title": e.opportunity.title,
                       "candidate": e.candidate, "method": e.retrieval.method,
                       "reason": e.retrieval.reason,
                       "derived_concepts": {label(c): ph for c, ph in e.concepts.items()}}
                      for e in evs],
        "feasibility": [{"id": e.opportunity.id, "title": e.opportunity.title,
                         "status": FEASIBILITY_LABELS[e.feasibility.status],
                         "checks": [{"check": c.name, "status": c.status, "detail": c.detail}
                                    for c in e.checks]} for e in cands],
        "fit": [{"id": e.opportunity.id, "title": e.opportunity.title,
                 "relevance": e.relevance.level, "score": e.score,
                 "supported": [label(c) for c in e.bridges],
                 "unsupported": [label(c) for c in e.missed],
                 "conflicts": [f"{label(c.preferred)} vs {label(c.found)}" for c in e.conflicts],
                 "match_level": MATCH_LABELS[e.match_level]} for e in cands],
        "uncertainty": [{"id": e.opportunity.id, "title": e.opportunity.title,
                         "items": [to_jsonable(u) for u in e.uncertainties]}
                        for e in cands if e.uncertainties],
        "ranking": {"policy": result.policy, "policy_label": POLICIES[result.policy]["label"],
                    "policy_description": POLICIES[result.policy]["description"],
                    "tie_breaks": [f"{c}: {m}" for c, m in TIE_BREAKS],
                    "order": [{"rank": e.rank, "title": e.opportunity.title,
                               "match_level": MATCH_LABELS[e.match_level], "score": e.score,
                               "reason": e.ranking.reason} for e in result.ranked],
                    "not_ranked": [{"title": e.opportunity.title,
                                    "match_level": MATCH_LABELS[e.match_level]}
                                   for e in evs if e.ranking is None]},
        "explanation": [{"title": r.evaluation.opportunity.title, "headline": r.explanation.headline}
                        for r in result.recommendations],
        "decision_support": [{"title": r.evaluation.opportunity.title, "verdict": r.brief.verdict,
                              "actions": r.brief.actions}
                             for r in result.recommendations],
        "recommended_ids": [r.evaluation.opportunity.id for r in result.recommendations],
    }


def design_examples(result: BrokerageResult) -> Dict[str, List[str]]:
    """Concrete instances, from this run, of each design decision the demo explains."""
    vol, evs = result.needs, result.evaluations
    cands = [e for e in evs if e.candidate]
    heard = heard_view(vol)
    hard = [f"{r['label']}: {r['value']}" for r in heard["requirements"]]
    soft = [f"{r['label']}: {r['value']}" + (f" ({r['note']})" if r["note"] else "")
            for r in heard["preferences"]]
    counts = {s: sum(c.status == s for e in cands for c in e.checks) for s in (PASS, FAIL, UNKNOWN)}
    first = {s: next((f"{e.opportunity.title}: {c.detail}" for e in cands for c in e.checks
                      if c.status == s and c.name != "exclusions"), None) for s in (FAIL, UNKNOWN)}
    rel_infeasible = [f"{e.opportunity.title}: relevant ({fit_text(e.relevance.level)}), but not "
                      f"possible ({e.failures[0].detail})" for e in result.excluded]
    rel_uncertain = [f"{e.opportunity.title}: {fit_text(e.relevance.level)}, but needs confirmation "
                     f"({e.unknowns[0].detail})" for e in cands if e.match_level == RELEVANT_UNCERTAIN]
    inferred = [f"Volunteer: {FIELD_LABELS[k].lower()} ({value_text(k, r.value)}) was inferred from "
                f"\"{r.quote}\", not said" for k, r in vol.requirements.items()
                if r.source == INFERRED]
    derived = [f"Listing: {e.opportunity.title} is assumed in person from "
               f"\"{e.opportunity.attr('mode').quote}\"; the record never says so"
               for e in evs if e.opportunity.attr("mode").provenance == DERIVED][:2]
    confirm = [f"{r.evaluation.opportunity.title}: before referral, confirm {c}"
               for r in result.recommendations for c in r.brief.confirm_before_referral]
    return {
        "hard_vs_preferences": [f"Requirements (decide what is possible): {'; '.join(hard)}",
                                f"Preferences (decide what fits best): {'; '.join(soft) or 'none stated'}"],
        "pass_fail_unknown": [f"Across {len(cands)} candidates: {counts[PASS]} PASS, {counts[FAIL]} FAIL, "
                              f"{counts[UNKNOWN]} UNKNOWN checks."]
                             + [f"Example {s.upper()}: {first[s]}" for s in (FAIL, UNKNOWN) if first[s]],
        "relevance_vs_feasibility": (rel_infeasible + rel_uncertain) or
                                    ["In this run every relevant role is also possible."],
        "evidence_vs_inference": (inferred + derived) or ["Nothing in this run was inferred or derived."],
        "human_confirmation": (confirm or ["Nothing to confirm: every recommendation is confirmed."])
                              + [DECISION_NOTE],
    }
