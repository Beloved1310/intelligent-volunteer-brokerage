"""The opportunity catalogue: provider records turned into Opportunity objects (data/opportunities.json).

Each record is kept verbatim, and each structured attribute says whether the record states it
(RECORD) or the system derived it (DERIVED). A CatalogueSource is anything with load(); a
TeamKinetic source would implement the same method (NFR9).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Protocol

from .concepts import DEFAULT_MAP, ConceptMap
from .domain import (DERIVED, NOT_APPLICABLE, NOT_RECORDED, PERIODS, RECORD, UNRECOGNISED, WEEK,
                     Attribute, Opportunity)
from .paths import DATA
from .schema import SchemaError, check

DEFAULT_CATALOGUE = DATA / "opportunities.json"


# ---- record -> structured attributes ------------------------------------

_DAYS = {d.lower(): d for d in WEEK}
_DAYS.update({"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu",
              "friday": "Fri", "saturday": "Sat", "sunday": "Sun"})


def _when_attributes(ww: str) -> Dict[str, Attribute]:
    low = ww.lower()
    attrs: Dict[str, Attribute] = {}
    found = list(re.finditer(r"\b(" + "|".join(_DAYS) + r")\b", low))
    days = tuple(dict.fromkeys(_DAYS[m.group(1)] for m in found))
    quote = " ... ".join(ww[m.start():m.end()] for m in found)
    attrs["days"] = (Attribute(days, RECORD, quote) if days
                     else Attribute((), NOT_RECORDED, note="The record gives no day."))
    if len(days) == 1:
        attrs["day"] = Attribute(days[0], RECORD, quote)
    elif days:   # several days: kept, never cut to the first (decision 03)
        attrs["day"] = Attribute(None, RECORD, quote, "The record gives more than one day; it does not "
                                 "say whether the role needs all of them.")
    else:
        attrs["day"] = Attribute(None, NOT_RECORDED, note="The record gives no day.")
    m = re.search(r"\b(" + "|".join(PERIODS) + r")s?\b", low)   # "Evenings" as well as "evening"
    attrs["period"] = (Attribute(m.group(1), RECORD, ww[m.start():m.end()]) if m
                       else Attribute(None, NOT_RECORDED, note="The record gives no time of day."))

    dist = re.search(r"(\d+(?:\.\d+)?)\s*miles?", low)
    online = re.search(r"\bonline\b", low)
    in_person = re.search(r"\bin person\b", low)
    said = lambda m: ww[m.start():m.end()]
    either = re.search(r"\bonline or in person\b|\bin person or online\b", low)
    if either:
        # A choice, not a contradiction: the volunteer may do it either way.
        attrs["mode"] = Attribute(None, RECORD, ww[either.start():either.end()],
                                  "The record offers online or in person.")
        attrs["modes_offered"] = Attribute(("online", "in_person"), RECORD, ww[either.start():either.end()])
    elif online and (in_person or dist):
        # The record contradicts itself: neither reading wins, and both quotes are kept (decision 03).
        other = in_person or dist
        attrs["mode"] = Attribute(None, RECORD, f"{said(online)} ... {said(other)}",
                                  f"The record says both \"{said(online)}\" and \"{said(other)}\".",
                                  conflict=True)
    elif online:
        attrs["mode"] = Attribute("online", RECORD, ww[online.start():online.end()])
    elif in_person:
        attrs["mode"] = Attribute("in_person", RECORD, ww[in_person.start():in_person.end()])
    elif dist:
        attrs["mode"] = Attribute("in_person", DERIVED, ww[dist.start():dist.end()],
                                  "The record gives a distance but does not say 'in person'; "
                                  "in person is derived from the distance.")
    else:
        attrs["mode"] = Attribute(None, NOT_RECORDED,
                                  note="The record does not say online or in person.")

    if attrs["mode"].value == "online":
        attrs["distance_miles"] = Attribute(None, NOT_APPLICABLE, note="Online role.")
    elif dist:
        attrs["distance_miles"] = Attribute(float(dist.group(1)), RECORD,
                                            ww[dist.start():dist.end()])
    else:
        nr = re.search(r"distance not recorded", low)
        attrs["distance_miles"] = Attribute(None, NOT_RECORDED,
                                            ww[nr.start():nr.end()] if nr else "",
                                            "The record does not give a distance.")
    return attrs


def parse_opportunity(d: dict, cmap: Optional[ConceptMap] = None) -> Opportunity:
    check(d, "opportunities", "opportunity",
          source=f"opportunity {d.get('id', '?')!r}" if isinstance(d, dict) else "opportunity")
    terms = (cmap or DEFAULT_MAP).requirement_terms
    record = dict(d["record"])
    attrs = _when_attributes(record.get("when_where", ""))
    req = record.get("requirement", "").strip()
    if not req or req.lower() in ("none listed", "none"):
        attrs["requirements"] = Attribute((), RECORD, req,
                                          "The record lists no requirement; this is not proof "
                                          "that none exists.")
    else:
        codes = tuple(terms.get(part.strip().lower(), UNRECOGNISED + part.strip())
                      for part in re.split(r";|\band\b", req) if part.strip())
        attrs["requirements"] = Attribute(codes, RECORD, req)
    return Opportunity(d["id"], d["title"], record, attrs, dict(d.get("restricted", {})))


# ---- catalogue sources (NFR9) ----------------------------------------------

class CatalogueSource(Protocol):
    """Anything that can supply opportunities. Replace JsonCatalogue to change the data source.

    This is where a TeamKinetic API, a knowledge-graph store or an OpenActive open-data feed
    would plug in. Each would return the same Opportunity objects, so no check, ranking or
    explanation changes. The mapping is in docs/decisions/12-data-and-deployment.md.
    """

    def load(self) -> List[Opportunity]:
        ...


class JsonCatalogue:
    """Opportunities from a JSON file of provider records (the exercise's fictional data)."""

    def __init__(self, path=DEFAULT_CATALOGUE, cmap: Optional[ConceptMap] = None):
        self.path, self.cmap = Path(path), cmap

    def load(self) -> List[Opportunity]:
        return [parse_opportunity(d, self.cmap) for d in self.raw()]

    def raw(self) -> List[dict]:
        """The records, checked against data/schemas/opportunities.schema.json, with unique ids."""
        with open(self.path, encoding="utf-8") as f:
            data = check(json.load(f), "opportunities", source=str(self.path))
        ids = [d["id"] for d in data["opportunities"]]
        repeated = sorted({i for i in ids if ids.count(i) > 1})
        if repeated:
            raise SchemaError(str(self.path), [f"opportunity ids must be unique; repeated: {repeated}"])
        return data["opportunities"]


def load_catalogue(path=DEFAULT_CATALOGUE) -> List[Opportunity]:
    return JsonCatalogue(path).load()


def load_raw_catalogue(path=DEFAULT_CATALOGUE) -> List[dict]:
    return JsonCatalogue(path).raw()
