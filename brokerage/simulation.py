"""Stage 12: the simulated volunteer journey.

A Session is what an interface drives. Each action (describe, correct,
verify a credential, set availability, change policy) produces new VolunteerNeeds, reruns the same
brokerage pipeline, and records a Step with a structured diff against the
previous step: which fields of the needs changed, which recommendations entered or
left, and, for each role that moved, which checks flipped and which changed
field caused it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .baseline import compare_with_brokerage
from .views import AUDIENCES, present, transition_view
from .interpret import apply_correction, interpret
from .knowledge import ConceptMap, label, load_catalogue
from .domain import BrokerageResult, Opportunity, VolunteerNeeds
from .pipeline import broker, ranking_under
from .retrieval import Retriever
from .ranking import DEFAULT_POLICY, POLICIES


@dataclass
class Step:
    number: int
    action: str
    detail: Dict[str, Any]
    result: BrokerageResult
    changes: Optional[Dict[str, Any]]
    baseline: Dict[str, Any]
    transition: Optional[Dict[str, Any]] = None   # previous vs new recommendations, and why
    alternative: Optional[Dict[str, Any]] = None  # the same evaluations under the other policy

    def label(self, audience: str = "panel") -> str:
        d = self.detail
        if self.action == "describe":
            if audience == "panel":
                text = d["statement"]
                return f"“{text[:70]}…”" if len(text) > 70 else f"“{text}”"
            return ("The volunteer described what they want" if self.number == 1
                    else "The volunteer's circumstances changed")
        if self.action == "correct":
            return ("We corrected what we understood" if audience == "volunteer"
                    else f"Interpretation corrected: {d['field']}")
        if self.action == "verify_credential":
            return f"Coordinator recorded {label(d['credential']).lower()} as {d['status']}"
        if self.action == "set_availability":
            return ("Your availability changed" if audience == "volunteer"
                    else f"Availability set to {', '.join(d['days'])}; {', '.join(d['periods'])}")
        if self.action == "set_policy":
            return ("The coordinator reviewed the options" if audience == "volunteer"
                    else f"Ranking policy: {POLICIES[d['policy']]['label']}")
        return self.action

    def to_dict(self, audience: str = "panel") -> Dict[str, Any]:
        """One step, containing only what the audience needs (NFR12)."""
        if audience not in AUDIENCES:
            raise ValueError(f"Unknown audience {audience!r}")
        top = [a.opportunity.title for a in self.result.recommended]
        out: Dict[str, Any] = {"number": self.number, "label": self.label(audience), "top": top,
                               "output": present(self.result, audience),
                               "transition": self.transition}
        if audience != "volunteer":
            out["policy_alternative"] = self.alternative
        if audience == "volunteer":
            out["changes"] = volunteer_changes(self.changes, self.result)
            return out
        out["changes"] = self.changes
        if audience == "panel":
            out.update({"action": self.action, "detail": self.detail, "baseline": self.baseline})
        return out


def volunteer_changes(changes: Optional[Dict[str, Any]], result: BrokerageResult) -> List[str]:
    if not changes:
        return []
    title = {a.opportunity.id: a.opportunity.title for a in result.evaluations}
    rec = changes["recommendations"]
    return ([f"New suggestion: {title[i]}." for i in rec["entered"]]
            + [f"No longer suggested: {title[i]}." for i in rec["left"]])


def policy_alternative(result: BrokerageResult) -> Dict[str, Any]:
    """What the other ranking policy would recommend from exactly the same evaluations."""
    current = [r.evaluation.opportunity.title for r in result.recommendations]
    others = {}
    for name, p in POLICIES.items():
        if name == result.policy:
            continue
        order = ranking_under(result, name)
        others[name] = {"label": p["label"], "description": p["description"], "order": order,
                        "same_as_current": order == current}
    return {"current": {"policy": result.policy, "label": POLICIES[result.policy]["label"],
                        "description": POLICIES[result.policy]["description"], "order": current},
            "alternatives": others,
            "note": "A ranking policy is a design choice, not an objective truth. Relevance "
                    "and feasibility are identical under every policy; only the order changes."}


def compare(before: BrokerageResult, after: BrokerageResult) -> Dict[str, Any]:
    fa, fb = before.needs.flat(), after.needs.flat()
    fields = {k: {"before": fa.get(k), "after": fb.get(k)}
              for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}
    rb = [a.opportunity.id for a in before.recommended]
    ra = [a.opportunity.id for a in after.recommended]

    roles = []
    for a in after.evaluations:
        b = before.by_id(a.opportunity.id)
        if (b.match_level, b.rank, b.score) == (a.match_level, a.rank, a.score):
            continue
        flipped, causes = [], set()
        for x, y in zip(b.checks, a.checks):
            if x.status != y.status:
                flipped.append({"check": y.name, "before": x.status, "after": y.status,
                                "detail": y.detail})
                causes |= {u for u in set(x.uses) | set(y.uses) if u in fields}
        if (b.relevance.level, b.score, b.candidate) != (a.relevance.level, a.score, a.candidate):
            causes |= {k for k in fields if k.startswith(("preference.", "avoid."))}
        if before.policy != after.policy:
            causes.add("policy")
        roles.append({"id": a.opportunity.id, "title": a.opportunity.title,
                      "match_level": {"before": b.match_level, "after": a.match_level},
                      "relevance": {"before": b.relevance.level, "after": a.relevance.level},
                      "feasibility": {"before": b.feasibility.status, "after": a.feasibility.status},
                      "rank": {"before": b.rank, "after": a.rank},
                      "fit_score": {"before": b.score, "after": a.score},
                      "checks_flipped": flipped,
                      "caused_by": sorted(causes) or ["ranking of other roles changed"]})
    return {
        "fields_changed": fields,
        "policy": None if before.policy == after.policy else {"before": before.policy,
                                                               "after": after.policy},
        "recommendations": {"before": rb, "after": ra,
                            "entered": [i for i in ra if i not in rb],
                            "left": [i for i in rb if i not in ra]},
        "roles": roles,
    }


class Session:
    def __init__(self, catalogue: Optional[List[Opportunity]] = None,
                 policy: str = DEFAULT_POLICY, retriever: Optional[Retriever] = None,
                 cmap: Optional[ConceptMap] = None):
        self.catalogue = catalogue if catalogue is not None else load_catalogue()
        self.policy = policy
        self.retriever, self.cmap = retriever, cmap
        self.steps: List[Step] = []

    @property
    def needs(self) -> Optional[VolunteerNeeds]:
        return self.steps[-1].result.needs if self.steps else None

    @property
    def current(self) -> Optional[Step]:
        return self.steps[-1] if self.steps else None

    def describe(self, statement: str) -> Step:
        """The volunteer says something, first time or as a change in circumstances."""
        return self._run("describe", {"statement": statement}, interpret(statement, self.needs, self.cmap))

    def correct(self, field: str, value: Any) -> Step:
        """The panel corrects one field of the interpretation."""
        return self._run("correct", {"field": field, "value": value},
                         apply_correction(self._require_needs(), field, value))

    def verify_credential(self, name: str, status: str = "verified") -> Step:
        """A coordinator resolves an uncertain credential."""
        return self._run("verify_credential", {"credential": name, "status": status},
                         apply_correction(self._require_needs(), f"credential.{name}", status))

    def set_policy(self, policy: str) -> Step:
        if policy not in POLICIES:
            raise ValueError(f"Unknown policy {policy!r}; choose from {list(POLICIES)}")
        self.policy = policy
        return self._run("set_policy", {"policy": policy}, self._require_needs())

    def set_availability(self, days: List[str], periods: List[str]) -> Step:
        """A scenario control: change when the volunteer is free, in one step."""
        needs = apply_correction(self._require_needs(), "days", days)
        return self._run("set_availability", {"days": list(days), "periods": list(periods)},
                         apply_correction(needs, "periods", periods))

    def _require_needs(self) -> VolunteerNeeds:
        if self.needs is None:
            raise RuntimeError("Describe the volunteer first.")
        return self.needs

    def _run(self, action: str, detail: Dict[str, Any], needs: VolunteerNeeds) -> Step:
        result = broker(needs, self.catalogue, self.policy, retriever=self.retriever,
                        cmap=self.cmap)
        changes = compare(self.current.result, result) if self.current else None
        transition = transition_view(self.current.result, result, changes) if changes else None
        step = Step(len(self.steps) + 1, action, detail, result, changes,
                    compare_with_brokerage(result, self.catalogue), transition,
                    policy_alternative(result))
        self.steps.append(step)
        return step

    def to_dict(self, audience: str = "panel") -> Dict[str, Any]:
        out: Dict[str, Any] = {"audience": audience,
                               "steps": [s.to_dict(audience) for s in self.steps]}
        if audience != "volunteer":
            out["policy"] = self.policy
        return out


def run_scenario(scenario: Dict[str, Any], catalogue=None, retriever: Optional[Retriever] = None,
                 cmap: Optional[ConceptMap] = None) -> Session:
    """Replay a scripted journey (data/scenarios.json). The same actions always give the same result."""
    s = Session(catalogue, scenario.get("policy", DEFAULT_POLICY), retriever, cmap)
    for step in scenario["steps"]:
        action = step["action"]
        if action == "describe":
            s.describe(step["statement"])
        elif action == "correct":
            s.correct(step["field"], step["value"])
        elif action == "verify_credential":
            s.verify_credential(step["credential"], step.get("status", "verified"))
        elif action == "set_availability":
            s.set_availability(step["days"], step["periods"])
        elif action == "set_policy":
            s.set_policy(step["policy"])
        else:
            raise ValueError(f"Unknown scenario action {action!r}")
    return s
