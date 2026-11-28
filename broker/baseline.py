"""Simple search and filter baselines used to compare with the broker."""
import re

from .filters import PASS, check_availability, check_distance, check_mode


def keyword_search(opportunities, keywords, limit=3):
    results = []
    for o in opportunities:
        text = (o["title"] + " " + o["record"]["involves"]).lower()
        hits = [k for k in keywords if re.search(r"(?<!\w)" + re.escape(k.lower()) + r"(?!\w)", text)]
        if hits:
            results.append((len(hits), o["title"], hits))
    results.sort(key=lambda r: (-r[0], r[1]))
    return results[:limit]


def filter_only(opportunities, vol):
    req = vol["requirements"]
    kept = []
    for o in opportunities:
        checks = [check_availability(o, req), check_mode(o, req), check_distance(o, req)]
        if all(c.status in (PASS, "unknown") for c in checks):
            kept.append(o["title"])
    return kept
