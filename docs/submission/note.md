# Intelligent brokering for volunteering: prototype note

Adefisayo Adejumo · KTP Associate exercise

## 1. Matching and data choices

A role can be **relevant** without being **feasible**, so relevance, feasibility and ranking are separate modules that never read each other's results.

**Volunteer.** The statement becomes **requirements** (days and times, online or in person, travel limit, credentials) and **preferences** (the kind of work, the format, who it is for). Each value keeps the words it came from. A hedged preference ("ideally") counts for half. Anything not said stays **unknown**.

**Role.** Each listing field is labelled *the record says*, *derived* or *not recorded*. "1 mile" gives a distance, but not that the role is in person. Form-filling has no recorded distance, so that check is unknown, not a pass.

**Find, filter, rank.**

1. **Find.** A concept map links different wording to one concept: "individually" means one to one, and "technology" and "get online" mean digital support. Only titles and descriptions are read, so "online" as a mode never counts as digital work.
2. **Filter (rules).** Each requirement gives *pass*, *fail* or *unknown*. A fail excludes the role. An unknown keeps the role but marks it *needs confirmation*, and the unknown becomes a named check for the coordinator. A role must match the *work* asked for, not just the format.
3. **Rank (score).** Roles are placed in bands: strong and confirmed, then weak and confirmed, then strong but needs checking. Within a band, fit score decides, then conflicts, then checks. The bands live in a data file.

**The trade-off: Case B.** Two roles remain. Form-filling is a strong fit, but its distance is not recorded. Digital skills facilitator is confirmed on every check, but it is a group session, which conflicts with the one-to-one preference. I rank the facilitator first. A referral that fails on an unchecked fact costs everyone. A visible conflict is something the volunteer can accept or reject. This is a judgement call, and a "fit first" policy, one line in the policy file, reverses it. The facilitator's reason asks the coordinator to check that group work is acceptable.

## 2. What I tested

| Role | Case A | Case B |
|---|---|---|
| Digital access buddy | **#1** strong, confirmed | Excluded: online. Shown as relevant but not possible |
| Digital skills facilitator | **#2** weaker, confirmed, group conflict | **#1** same |
| Form-filling volunteer | **#3** strong, distance unknown | **#2** same |
| Youth reading mentor | Not recommended: format match only, clearance unknown | Same |
| Conversation partner | Excluded: 5 miles | Same |
| Food parcel packer, Community café host | Not relevant (café is also daytime) | Same |

**Expected against actual.** Case A: I expected the buddy first, the missing distance flagged and the clearance question raised, not answered. All three happened. Case B: I expected the buddy to drop out with its reason shown and no weak role added to fill three places. It returned two roles, and the trace shows the online check changed from pass to fail.

**Keyword search (Case B).** It returns the same three roles for both cases. Its top result is the buddy, which the volunteer can no longer do. It finds Form-filling only through "online" in "online forms" and ignores the missing distance.

**Limitation.** I wrote the rules, the concept map and the expected outcomes from the same seven records. Passing tests show the system follows my design, not that the design is right. On 15 held-out statements, the concept map found 49% of relevant roles and an embedding model 57%. The rules rejected every model suggestion without evidence of fit. This exposed two faults, missed negation and format-only matches. I fixed both: "I can't do group work" had been read as a wish for group work, and is now a hard no. No unsuitable role is now recommended, but negation is still matched by listed phrasings, so an unusual one can still be missed.

**Next check.** I would ask three coordinators to label 30 real statement and listing pairs without seeing the system's output, then compare their labels with its verdicts. Where coordinators disagree, the call stays with a person.

## 3. Research priorities

**1. Can live records support hard constraints?** With TeamKinetic staff, I would audit about 200 listings and interview coordinators, measuring how often distance, mode, schedule and requirements are structured, free text or missing. *Decision it changes:* which checks can be rules and which stay with the coordinator, and whether to improve the listing form first or extract facts from text.

**2. How do volunteers describe what they want, and which shortlist do they act on?** With NTU researchers, I would collect anonymised sign-up text and search queries, then show volunteers and coordinators both ranking policies on the same cases. *Decision it changes:* the Case B trade-off, and whether retrieval needs a language model or only a larger concept map.

## 4. First release and biggest challenge

**Build first:** a shortlist for coordinators, alongside existing search. It applies the hard checks, gives a reason per role and lists what to check before referral. Model suggestions are shown to coordinators only; only rules recommend.
**Defer:** recommendations sent directly to volunteers, the conversational assistant, the knowledge graph, learned ranking and ODI data exchange. Both fit the current data model without a redesign: the concept map is already a controlled vocabulary that maps onto a SKOS concept scheme for a knowledge graph, and each listing's title, activity, schedule and venue map onto ODI's OpenActive (schema.org) session fields, though volunteer roles and safeguarding checks would need an extension and volunteers' own data would never be published (decision 12).

**Biggest challenge: getting unknown facts resolved, not just flagged.** A flag only helps if coordinators act on it; too many teach them to ignore it. I would prompt for the fields that most often block referrals when a listing is written, and keep each check answerable in one message.

**How I would know it is working:**

- the share of flagged checks resolved before the volunteer is contacted, and how long they take;
- referrals that later fail on a fact, split by whether the system flagged it;
- the missing-field rate in new listings, which should fall.

**What I bring:** data models that record where each fact came from, traceable rules and tests that check claims. For example, [at Example Org I built a referral-tracking data model that recorded the source of every field for 1,200 case records, which cut data-quality queries by 40% in six months]. I would rely on NTU for research design and volunteering expertise, and on TeamKinetic for the real data and coordinator workflows.

## Tools used

Python standard library engine, Next.js interface, embeddings (all-MiniLM-L6-v2) computed once offline. I used Claude Code to draft code, tests and documentation. I set the design rules, reviewed every change and checked behaviour with 225 unit tests and 73 scenario claims, all passing. It drafted the held-out answer key, which I am reviewing.
