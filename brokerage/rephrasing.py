"""The same needs in other words: one case read twice and compared with its case file (decision 01)."""
from __future__ import annotations

from typing import Dict, Optional

from .concepts import label
from .domain import BrokerageResult, VolunteerNeeds
from .vocabulary import NOT_STATED, REQUIREMENT_FIELDS
from .wording import CREDENTIAL_TEXT, FEASIBILITY_LABELS, FIELD_LABELS, value_text


READING_LABELS = {"understood": "Understood", "missed": "Missed", "misread": "Misread"}


NOT_HEARD = "not heard"




def _fact_text(field: str, value) -> str:
    """A case-file field's value in words, whether it came from the case file or from a reading."""
    kind = field.partition(".")[0]
    if kind == "preference":
        return "wanted" if value >= 1 else "if possible"
    if kind == "credential":
        return CREDENTIAL_TEXT.get(value, value)
    return value_text(field, value)


def _fact_label(field: str) -> str:
    kind, _, name = field.partition(".")
    return label(name).capitalize() if kind in ("preference", "credential") else FIELD_LABELS[field]


def _verdict(row: Dict, heard: bool) -> str:
    if row["agrees"] and heard:
        return "understood"
    if not heard:
        return "missed"
    # A wish heard at another strength is still heard; the strength shows in the text.
    if row["field"].startswith("preference.") and row["case_file"] is not None:
        return "understood"
    return "misread"


def _reading(vol: VolunteerNeeds, row: Optional[Dict]) -> Dict:
    """One case-file field as this wording was read: the value in words, and the words behind it."""
    heard = bool(row) and row["how"] != NOT_STATED and row["interpreted"] is not None
    if not heard:
        # Heard, but not as a value the checks can use (a travel time, not miles): still missed.
        f = vol.requirement(row["field"]) if row and row["field"] in REQUIREMENT_FIELDS else None
        quote = f.quote if f else ""
        return {"text": "not as a value the checks can use" if quote else NOT_HEARD, "quote": quote,
                "how": row["how"] if quote else NOT_STATED, "verdict": "missed",
                "verdict_label": READING_LABELS["missed"]}
    field = row["field"]
    kind, _, name = field.partition(".")
    if kind == "preference":
        f = vol.preferences.get(name)
    elif kind == "credential":
        f = vol.credential(name)
    else:
        f = vol.requirement(field)
    verdict = _verdict(row, heard)
    return {"text": _fact_text(field, row["interpreted"]),
            "quote": f.quote if f else "",
            "how": row["how"], "verdict": verdict, "verdict_label": READING_LABELS[verdict]}


def _outcome(result: BrokerageResult) -> Dict:
    return {"recommended": [{"title": r.evaluation.opportunity.title,
                             "status": FEASIBILITY_LABELS[r.evaluation.feasibility.status]}
                            for r in result.recommendations],
            "excluded": [e.opportunity.title for e in result.excluded]}


def rephrasing_view(title: str, wordings: Dict[str, Dict]) -> Dict:
    """Two wordings of one case, each compared field by field with the case file (decision 01).

    `wordings` maps "original" and "rephrased" to {statement, result, check}, where `check` is the
    case-file comparison for that result's needs. Rows are matched by field, not position: a
    wording can hear a wish the other does not."""
    by_field = {k: {r["field"]: r for r in w["check"]["rows"]} for k, w in wordings.items()}
    fields = list(dict.fromkeys(f for rows in by_field.values() for f in rows))
    rows = []
    for field in fields:
        case_value = next(r[field]["case_file"] for r in by_field.values() if field in r)
        readings = {k: _reading(w["result"].needs, by_field[k].get(field)) for k, w in wordings.items()}
        if case_value is None and all(r["text"] == NOT_HEARD for r in readings.values()):
            continue
        rows.append({"field": field, "label": _fact_label(field),
                     "case_file": "not in the case file" if case_value is None
                     else _fact_text(field, case_value), **readings})
    return {"case": title, "rows": rows,
            "wordings": {k: {"statement": w["statement"],
                             "not_understood": w["result"].needs.unused,
                             "outcome": _outcome(w["result"])} for k, w in wordings.items()},
            "counts": {k: {v: sum(r[k]["verdict"] == v for r in rows) for v in READING_LABELS}
                       for k in wordings},
            "verdict_labels": READING_LABELS}
