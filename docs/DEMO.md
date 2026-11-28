# Demonstration runbook

A five-minute walkthrough for the interview panel, with time for questions. Everything on screen comes from the live run of the engine.

## Before the panel arrives

```
(cd frontend && npm install && npm run build)   # once, if frontend/out doesn't exist
python app.py            # open http://127.0.0.1:8000. It opens on Case A, already run.
python evaluate.py       # optional: 8/8 designed-behaviour tests, 71/71 claims
```

If you've been experimenting, press **Start over** in the strip at the top of the page.

## The walkthrough (one page per step; use **Next** at the bottom of each page, or the top bar)

| # | Section | Say (one line) | Point at |
|---|---|---|---|
| 1 | Why this exists | "This started with my own search for volunteering after moving to the UK. It's a starting point, not a claim about everyone." | The principle box |
| 2 | What does the volunteer want? | "The supplied Case A, in the volunteer's own words." | The statement |
| 3 | What the broker heard | "Must-haves, wishes, and what's not sure yet. Every value says where it came from." | *Mode*: in person is **assumed** from the travel limit. *Eligibility*: unknown. Press **Edit** on a value to correct it. Open *Compared with the case file*: the difference is how "ideally" is weighted. |
| 4 | How each role was checked | "Found from what roles involve, not their titles. All seven are checked." | "one to one" ↔ "individually". Café host excluded (daytime). Form-filling distance UNKNOWN. **Show reasons** for the detail. |
| 5 | Best matches | "Fit and feasibility are separate. A wish that doesn't match isn't a failed requirement." | Form-filling: *Strong fit · Needs confirmation*, with *? Distance*. Facilitator: the group-work conflict, still recommended. Switch to **For the coordinator**. Open *Ranking rule* for the other rule's order. |
| 6 | Before referral | "Each check says who can answer it." | Distance: the organisation. Clearance and flexibility: the volunteer. |
| 7 | When life changes | Press **Apply this change**. "Same engine, same records, one changed circumstance." | Digital access buddy: *still relevant, no longer possible*. mode PASS → FAIL. Next steps. |
| 8 | What it can't do yet | "These are part of the demonstration." | The figures (7 records, 9 concepts, 45 phrases) and the research questions |

## Likely questions, and where to go

| Question | Go to |
|---|---|
| "Is this just keyword search?" | *Behind the scenes → vs keyword search*, after Case B: keyword search still ranks Digital access buddy first. |
| "Did it really read all that from the sentence?" | Section 3: each value's source, and the case-file comparison. |
| "Why is a weaker fit ranked first?" | Section 5: the ranking policy and the other policy's order. It's a policy choice, not an objective truth. |
| "How do you know it works?" | *Behind the scenes → Tests*. They show the *designed* behaviour holds, not real-world accuracy. |
| "Where would AI fit?" | Limitations → *Small vocabulary*. It could suggest candidates and phrases for a person to approve; explicit checks still decide eligibility. |
| "Why did you build it this way?" | docs/DECISIONS.md: 82 decisions, including the reversals. |

## If the page breaks

```
python app.py                                  # restart the server; without a build it serves the original page in web/
npm --prefix frontend run check:browser        # with the server running: says which flow is broken
```

*Behind the scenes → How it decided* shows every check for every role, which covers what the old command-line trace printed.
