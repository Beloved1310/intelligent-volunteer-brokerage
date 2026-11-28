# Demonstration runbook

A five-minute walkthrough for the interview panel, with time for questions. Everything on screen comes from the live run of the engine.

## Before the panel arrives

```
python app.py            # open http://127.0.0.1:8000. It opens on Case A, already run.
python run.py --both     # optional: the same two cases on the command line
python evaluate.py       # optional: 8/8 designed-behaviour tests, 71/71 claims
```

If you've been experimenting, press **Back to the supplied Case A**.

## The walkthrough (one page, top to bottom)

| # | Section | Say (one line) | Point at |
|---|---|---|---|
| 1 | Where the idea comes from | "This started with my own search for volunteering after moving to the UK. It's a starting point, not a claim about everyone." | The principle box |
| 2 | What the volunteer wants | "The supplied Case A, in the volunteer's own words." | The statement |
| 3 | What the broker understood | "Hard requirements, preferences and what's uncertain. Every value says where it came from." | *Mode*: in person is **assumed** from the travel limit. *Eligibility*: unknown. The case-file comparison: the only difference is how "ideally" is weighted. |
| 4 | Found and checked | "Found from what roles involve, not their titles. All seven are checked." | "one to one" ↔ "individually". Café host excluded (daytime). Form-filling distance UNKNOWN. |
| 5 | Recommendations | "Fit and feasibility are separate. A preference mismatch isn't a failed requirement." | Form-filling: *Strong fit · Needs confirmation*. Facilitator: the group-work conflict, still recommended. Switch to the **Coordinator's view**. Show the other policy's order. |
| 6 | Coordinator verifies | "Each check says who can answer it." | Distance: the organisation. Clearance and flexibility: the volunteer. |
| 7 | Case B | Press **Apply Case B**. "Same engine, same records, one changed circumstance." | Digital access buddy: *still relevant, no longer possible*. mode PASS → FAIL. Next steps. |
| 8 | Limitations | "These are part of the demonstration." | The figures (7 records, 9 concepts, 45 phrases) and the research questions |

## Likely questions, and where to go

| Question | Go to |
|---|---|
| "Is this just keyword search?" | *Compared with a simple keyword search*, after Case B: keyword search still ranks Digital access buddy first. |
| "Did it really read all that from the sentence?" | Section 3: each value's source, and the case-file comparison. |
| "Why is a weaker fit ranked first?" | Section 5: the ranking policy and the other policy's order. It's a policy choice, not an objective truth. |
| "How do you know it works?" | *For the panel → Designed-behaviour tests*. They show the *designed* behaviour holds, not real-world accuracy. |
| "Where would AI fit?" | Limitations → *Small vocabulary*. It could suggest candidates and phrases for a person to approve; explicit checks still decide eligibility. |
| "Why did you build it this way?" | docs/DECISIONS.md: 71 decisions, including the reversals. |

## If the page breaks

```
python run.py --both --compare --trace   # both cases, every check, the keyword comparison
```
