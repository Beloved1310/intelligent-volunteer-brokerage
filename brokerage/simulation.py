"""Replay volunteer actions and record changes to needs and matches."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .validation import clean_statement
from .baseline import compare_with_brokerage
from .changes import coordinator_update, transition_view
from .views import AUDIENCES, present
from .corrections import apply_correction
from .interpret import interpret
from .catalogue import load_catalogue
from .concepts import ConceptMap, label
from .domain import BrokerageResult, Opportunity, VolunteerNeeds
from .pipeline import broker, ranking_under
from .retrieval import Retriever
from .ranking import DEFAULT_POLICY, POLICIES, check_policy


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
    update: Optional[Dict[str, Any]] = None       # the change as the coordinator reads it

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
                    else f"Availability set to {', '.join(d['days'])} · {', '.join(d['periods'])}")
        if self.action == "set_policy":
            return ("The coordinator reviewed the options" if audience == "volunteer"
                    else f"Ranking policy: {POLICIES[d['policy']]['label']}")
        return self.action

    def to_dict(self, audience: str = "panel") -> Dict[str, Any]:
        """One step, containing only what the audience needs (NFR12)."""
        check_audience(audience)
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
        if audience == "coordinator":
            out["update"] = self.update
        if audience == "panel":
            out.update({"action": self.action, "detail": self.detail, "baseline": self.baseline})
        return out


def check_audience(audience: str) -> str:
    if audience not in AUDIENCES:
        raise ValueError(f"Unknown audience {audience!r}. Choose from {list(AUDIENCES)}")
    return audience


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
            "note": "Ranking is a design choice, not an objective truth. Both policies use the same "
                    "checks. Only the order changes."}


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
        self.policy = check_policy(policy)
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
                         apply_correction(self._require_needs(), field, value, self.cmap))

    def verify_credential(self, name: str, status: str = "verified") -> Step:
        """A coordinator resolves an uncertain credential."""
        return self._run("verify_credential", {"credential": name, "status": status},
                         apply_correction(self._require_needs(), f"credential.{name}", status,
                                          self.cmap))

    def set_policy(self, policy: str) -> Step:
        self.policy = check_policy(policy)
        return self._run("set_policy", {"policy": policy}, self._require_needs())

    def set_availability(self, days: List[str], periods: List[str]) -> Step:
        """A scenario control: change when the volunteer is free, in one step."""
        needs = apply_correction(self._require_needs(), "days", days, self.cmap)
        return self._run("set_availability", {"days": list(days), "periods": list(periods)},
                         apply_correction(needs, "periods", periods, self.cmap))

    def _require_needs(self) -> VolunteerNeeds:
        if self.needs is None:
            raise RuntimeError("Describe the volunteer first.")
        return self.needs

    def _run(self, action: str, detail: Dict[str, Any], needs: VolunteerNeeds) -> Step:
        result = broker(needs, self.catalogue, self.policy, retriever=self.retriever,
                        cmap=self.cmap)
        changes = compare(self.current.result, result) if self.current else None
        transition = transition_view(self.current.result, result, changes) if changes else None
        update = (coordinator_update(self.current.result, result, changes, action)
                  if changes else None)
        step = Step(len(self.steps) + 1, action, detail, result, changes,
                    compare_with_brokerage(result, self.catalogue), transition,
                    policy_alternative(result), update)
        self.steps.append(step)
        return step

    def to_dict(self, audience: str = "panel") -> Dict[str, Any]:
        out: Dict[str, Any] = {"audience": audience,
                               "steps": [s.to_dict(audience) for s in self.steps]}
        if audience != "volunteer":
            out["policy"] = self.policy
        return out


# action name -> (the fields it needs, how to apply it). One place to add a new action.
ACTIONS: Dict[str, tuple] = {
    "describe": (("statement",), lambda s, a: s.describe(clean_statement(a["statement"]))),
    "correct": (("field", "value"), lambda s, a: s.correct(a["field"], a["value"])),
    "verify_credential": (("credential",),
                          lambda s, a: s.verify_credential(a["credential"], a.get("status", "verified"))),
    "set_availability": (("days", "periods"), lambda s, a: s.set_availability(a["days"], a["periods"])),
    "set_policy": (("policy",), lambda s, a: s.set_policy(a["policy"])),
}


def apply_action(session: Session, step: Dict[str, Any]) -> Step:
    """Apply one journey action, failing with a clear message if it is malformed."""
    if not isinstance(step, dict):
        raise ValueError(f"Each step must be an object, not {type(step).__name__}")
    action = step.get("action")
    if action not in ACTIONS:
        raise ValueError(f"Unknown scenario action {action!r}. Choose from {list(ACTIONS)}")
    needed, apply = ACTIONS[action]
    missing = [k for k in needed if k not in step]
    if missing:
        raise ValueError(f"The {action!r} action needs {missing}")
    return apply(session, step)


def run_scenario(scenario: Dict[str, Any], catalogue=None, retriever: Optional[Retriever] = None,
                 cmap: Optional[ConceptMap] = None) -> Session:
    """Replay a scripted journey (data/scenarios.json). The same actions always give the same result."""
    steps = scenario.get("steps")
    if not isinstance(steps, list):
        raise ValueError("A journey needs a list of steps")
    s = Session(catalogue, scenario.get("policy") or DEFAULT_POLICY, retriever, cmap)
    for step in steps:
        apply_action(s, step)
    return s
