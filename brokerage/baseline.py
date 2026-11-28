"""FR13: a naive keyword search, run on the same input, for comparison.

The baseline does what a simple search box does: take the content words of
everything the volunteer has said, count exact word matches in each listing's
title and activity text, and return the top three. No concepts, no
constraints, no notion of negation, so "I can no longer volunteer online" still
counts "online" as a reason to show online roles.

compare_with_brokerage() lines its results up against the brokerage result
and explains each disagreement from the brokerage's own evidence. Nothing in
the comparison is written by hand per case.
"""
from __future__ import annotations

import re
from typing import Dict, List

from .knowledge import label
from .domain import (FIT_LABELS, MATCH_LABELS, NOT_RELEVANT, RELEVANT_INFEASIBLE,
                     RELEVANT_UNCERTAIN, STATUS_LABELS, BrokerageResult,
                    Opportunity)

STOPWORDS = set("""
a about after again all already also am an and any are as at be been being but by can can't
cannot could do does don't for from had has have help i i'd i'm if in into is it its just know
like me more my new no not now of on one only or other our out people same so some still than
that the their them then there they this those to too up us use using very want was we were
what when where which while who will with would you your ideally fine stays else everything
longer than miles mile three two four five travel volunteer volunteering role skills
""".split())


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z][a-z']+", text.lower().replace("’", "'"))


def keyword_search(statement: str, catalogue: List[Opportunity], limit: int = 3) -> List[Dict]:
    query = [w for w in dict.fromkeys(_words(statement)) if w not in STOPWORDS]
    scored = []
    for opp in catalogue:
        text = set(_words(opp.title + " " + opp.involves))
        hits = [w for w in query if w in text]
        if hits:
            scored.append((len(hits), opp.title, opp.id, hits))
    scored.sort(key=lambda r: (-r[0], r[1]))
    return [{"id": i, "title": t, "hits": h} for _, t, i, h in scored[:limit]]


def compare_with_brokerage(result: BrokerageResult, catalogue: List[Opportunity]) -> Dict:
    statement = " ".join(result.needs.statements)
    query = [w for w in dict.fromkeys(_words(statement)) if w not in STOPWORDS]
    keyword = keyword_search(statement, catalogue)
    rec_ids = [a.opportunity.id for a in result.recommended]

    rows = []
    for k in keyword:
        a = result.by_id(k["id"])
        if a.match_level == RELEVANT_INFEASIBLE:
            verdict = "Excluded: " + " ".join(c.detail for c in a.failures)
        elif a.match_level == NOT_RELEVANT:
            verdict = "Not relevant: it offers none of the activities the volunteer asked for."
        elif a.rank in range(1, len(rec_ids) + 1):
            verdict = f"Recommended #{a.rank} ({MATCH_LABELS[a.match_level].lower()})."
            if a.match_level == RELEVANT_UNCERTAIN:
                verdict += " Needs confirmation: " + a.unknowns[0].detail
        else:
            verdict = f"Viable but ranked #{a.rank}, below the top three."
        rows.append({**k, "brokerage": verdict, "brokerage_match_level": a.match_level})

    kw_ids = [k["id"] for k in keyword]
    missed = []
    for a in result.recommended:
        if a.opportunity.id in kw_ids:
            continue
        bridges = [f"{b.volunteer_side()}, the listing says "
                   f"\"{b.listing_says}\" ({label(b.concept)})"
                   for b in a.bridges.values()
                   if b.from_words and b.volunteer_said.lower() != b.listing_says.lower()]
        offers = " and ".join(label(c) for c in a.bridges)
        why = ("The wording differs: " + "; ".join(bridges) + ".") if bridges else \
              (f"It shares fewer of the volunteer's exact words, although it offers {offers}, "
               f"which the volunteer asked for.")
        missed.append({"id": a.opportunity.id, "title": a.opportunity.title, "rank": a.rank,
                       "why_keyword_missed_it": why})

    infeasible = [r for r in rows if r["brokerage_match_level"] in (RELEVANT_INFEASIBLE, NOT_RELEVANT)]
    findings = []
    if infeasible:
        findings.append(f"{len(infeasible)} of the keyword search's {len(rows)} results cannot be "
                        f"recommended: " + "; ".join(f"{r['title']} ({r['brokerage']})"
                                                     for r in infeasible))
    if missed:
        findings.append(f"Keyword search misses {len(missed)} of the brokerage's recommendations: "
                        + "; ".join(f"{m['title']} ({m['why_keyword_missed_it']})" for m in missed))
    if not findings:
        findings.append("Here the keyword search and the brokerage agree on every listing it "
                        "returns; the brokerage still adds the checks and reasons.")
    return {"query_words": query, "keyword_results": rows, "missed_by_keyword": missed,
            "brokerage_results": [{"id": a.opportunity.id, "title": a.opportunity.title,
                                   "rank": a.rank, "match_level": MATCH_LABELS[a.match_level],
                                   "fit": FIT_LABELS[a.relevance.level],
                                   "status": STATUS_LABELS[a.feasibility.status]}
                                  for a in result.recommended],
            "findings": findings, "lessons": lessons(result, rows, missed)}


def lessons(result: BrokerageResult, rows: List[Dict], missed: List[Dict]) -> Dict[str, List[str]]:
    """The two points the comparison exists to make, each argued from this run's data."""
    rel_feas, kw_brok = [], []
    for r in rows:
        a = result.by_id(r["id"])
        words = ", ".join(f"\"{h}\"" for h in r["hits"])
        if a.match_level == RELEVANT_INFEASIBLE:
            rel_feas.append(f"Keyword search shows {a.opportunity.title} (it contains {words}). "
                            f"The brokerage agrees it is relevant ({FIT_LABELS[a.relevance.level].lower()}), "
                            f"but it is not possible: {a.failures[0].detail}")
        elif a.match_level == RELEVANT_UNCERTAIN:
            rel_feas.append(f"Keyword search shows {a.opportunity.title} with no warning. The "
                            f"brokerage finds it relevant ({FIT_LABELS[a.relevance.level].lower()}), "
                            f"but it needs confirmation: {a.unknowns[0].detail}")
        elif a.match_level == NOT_RELEVANT:
            kw_brok.append(f"Keyword search shows {a.opportunity.title} only because it contains "
                           f"{words}. It offers none of the activities the volunteer asked for.")
    for m in missed:
        kw_brok.append(f"Keyword search misses {m['title']}, which the brokerage ranks "
                       f"#{m['rank']}. {m['why_keyword_missed_it']}")
    if rows and result.recommended and rows[0]["id"] != result.recommended[0].opportunity.id:
        top = result.recommended[0]
        kw_brok.append(f"Keyword search ranks {rows[0]['title']} first because it shares the most "
                       f"words ({len(rows[0]['hits'])}). The brokerage ranks {top.opportunity.title} "
                       f"first: {FIT_LABELS[top.relevance.level].lower()}, "
                       f"{STATUS_LABELS[top.feasibility.status].lower()}.")
    if not rel_feas:
        rel_feas.append("Here every keyword result happens to be possible, but keyword search never "
                        "looked: it checks no availability, mode, distance or eligibility, so it "
                        "cannot say which results are confirmed.")
    if not kw_brok:
        kw_brok.append("Here the words happen to overlap, so keyword search finds the same roles. "
                       "Change the wording (try the 'different words' demonstration) and it does not.")
    return {"relevance_is_not_feasibility": rel_feas, "keyword_is_not_brokerage": kw_brok}
