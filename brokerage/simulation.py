"""Stage 12: the simulated volunteer journey.

A Session is what an interface drives. Each action (describe, correct,
verify a credential, change policy) produces a new profile, reruns the same
brokerage pipeline, and records a Step with a structured diff against the
previous step: which profile fields changed, which recommendations entered or
left, and, for each role that moved, which checks flipped and which changed
field caused it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .baseline import compare_with_brokerage
from .explain import present
from .interpret import apply_correction, interpret
from .knowledge import load_catalogue
from .model import BrokerageResult, Opportunity, VolunteerProfile
from .pipeline import broker
from .ranking import DEFAULT_POLICY, POLICIES


@dataclass
class Step:
    number: int
    action: str
    detail: Dict[str, Any]
    result: BrokerageResult
    changes: Optional[Dict[str, Any]]
    baseline: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {"number": self.number, "action": self.action, "detail": self.detail,
                "changes": self.changes, "output": present(self.result),
                "baseline": self.baseline}


def compare(before: BrokerageResult, after: BrokerageResult) -> Dict[str, Any]:
    fa, fb = before.profile.flat(), after.profile.flat()
    fields = {k: {"before": fa.get(k), "after": fb.get(k)}
              for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}
    rb = [a.opportunity.id for a in before.recommended]
    ra = [a.opportunity.id for a in after.recommended]

    roles = []
    for a in after.assessments:
        b = before.by_id(a.opportunity.id)
        if (b.category, b.rank, b.score) == (a.category, a.rank, a.score):
            continue
        flipped, causes = [], set()
        for x, y in zip(b.checks, a.checks):
            if x.status != y.status:
                flipped.append({"check": y.name, "before": x.status, "after": y.status,
                                "detail": y.detail})
                causes |= {u for u in set(x.uses) | set(y.uses) if u in fields}
        if (b.fit, b.score, b.candidate) != (a.fit, a.score, a.candidate):
            causes |= {k for k in fields if k.startswith(("preference.", "avoid."))}
        if before.policy != after.policy:
            causes.add("policy")
        roles.append({"id": a.opportunity.id, "title": a.opportunity.title,
                      "category": {"before": b.category, "after": a.category},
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
                 policy: str = DEFAULT_POLICY):
        self.catalogue = catalogue if catalogue is not None else load_catalogue()
        self.policy = policy
        self.steps: List[Step] = []

    @property
    def profile(self) -> Optional[VolunteerProfile]:
        return self.steps[-1].result.profile if self.steps else None

    @property
    def current(self) -> Optional[Step]:
        return self.steps[-1] if self.steps else None

    def describe(self, statement: str) -> Step:
        """The volunteer says something, first time or as a change in circumstances."""
        return self._run("describe", {"statement": statement}, interpret(statement, self.profile))

    def correct(self, field: str, value: Any) -> Step:
        """The panel corrects one field of the interpretation."""
        return self._run("correct", {"field": field, "value": value},
                         apply_correction(self._require_profile(), field, value))

    def verify_credential(self, name: str, status: str = "verified") -> Step:
        """A coordinator resolves an uncertain credential."""
        return self._run("verify_credential", {"credential": name, "status": status},
                         apply_correction(self._require_profile(), f"credential.{name}", status))

    def set_policy(self, policy: str) -> Step:
        if policy not in POLICIES:
            raise ValueError(f"Unknown policy {policy!r}; choose from {list(POLICIES)}")
        self.policy = policy
        return self._run("set_policy", {"policy": policy}, self._require_profile())

    def _require_profile(self) -> VolunteerProfile:
        if self.profile is None:
            raise RuntimeError("Describe the volunteer first.")
        return self.profile

    def _run(self, action: str, detail: Dict[str, Any], profile: VolunteerProfile) -> Step:
        result = broker(profile, self.catalogue, self.policy)
        changes = compare(self.current.result, result) if self.current else None
        step = Step(len(self.steps) + 1, action, detail, result, changes,
                    compare_with_brokerage(result, self.catalogue))
        self.steps.append(step)
        return step

    def to_dict(self) -> Dict[str, Any]:
        return {"policy": self.policy, "steps": [s.to_dict() for s in self.steps]}


def run_scenario(scenario: Dict[str, Any], catalogue=None) -> Session:
    """Replay a scripted journey from data/scenarios.json."""
    s = Session(catalogue, scenario.get("policy", DEFAULT_POLICY))
    for step in scenario["steps"]:
        action = step["action"]
        if action == "describe":
            s.describe(step["statement"])
        elif action == "correct":
            s.correct(step["field"], step["value"])
        elif action == "verify_credential":
            s.verify_credential(step["credential"], step.get("status", "verified"))
        elif action == "set_policy":
            s.set_policy(step["policy"])
        else:
            raise ValueError(f"Unknown scenario action {action!r}")
    return s
