# Demo runbook

Use this guide to present the app. Results come from a live engine run.

## Get ready

Build the interface once, then start the server:

```sh
cd frontend
npm install
npm run build
cd ..
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The app starts empty. **Tell us** is pre-filled with Case A; choose **Find matches** to run it. Choose **Start over** to reset the journey.

If you cannot run it locally, use the [deployed app](https://intelligent-volunteer-brokerage-fro.vercel.app/). It uses the same engine. Keep a local copy ready in case the venue's network fails.

You can check the demo before presenting:

```sh
python evaluate.py
```

## Walkthrough

Choose **Next** or select a page from the top navigation. Steps 2 to 5 are one page, one step at a time: use **Next** and **Back** at the bottom.

| Step | Page | What to say | What to show |
|---|---|---|---|
| – | Dashboard (home) | “This started with my own search for volunteering after moving to the UK. It is one person's starting point, not a claim about everyone.” | The principle box. |
| 1 | Tell us | “Here is Case A in the volunteer's own words. Results come from this request.” | Show the statement and choose **Find matches**. Optionally show that **From request to match** is empty before the request. |
| 2 | Heard | “The app separates must-haves, preferences and things it does not know yet.” | Show where values came from. Edit a value, then open **Compared with the case file**. The difference is how “ideally” is weighted. |
| 3 | Checked | “Roles are found by activity, then checked against the volunteer's needs.” | Choose **Next: Check the roles**. Point out that “one to one” and “individually” share a concept. Open **Show reasons**. |
| 4 | Matches | “A preference conflict can lower a role's fit without ruling it out.” | Choose **Next: Show the best matches**. Show a recommendation that still needs confirmation. |
| 5 | Life changes | “The volunteer's circumstances changed, so the app reran the checks.” | Choose **Next: Try a change**, then **Apply this change**. Compare results and show the changed check. |
| – | For coordinators (top bar) | “The coordinator sees the same run without the volunteer's original words. Each open question says who can answer it.” | Select **Form-filling volunteer** to see the distance check. Open a ruled-out role and **Ranking rule**. Show that only a coordinator can verify clearance. |
| – | Limits (Behind the scenes) | “These are the limits of this demonstration and the questions to research before a pilot.” | The evidence figures and research questions. |

## Questions you may be asked

| Question | Where to answer |
|---|---|
| “Is this just keyword search?” | **Behind the scenes → vs keyword search** compares the keyword baseline with the broker. |
| “How did it understand that sentence?” | **What the broker heard** (step 2) shows each interpreted value and its source. |
| “Why is a weaker fit ranked first?” | **For coordinators → Ranking rule** shows the selected policy and the other policy's order. Say it plainly: in Case B, Confirmed first puts the weak-fit group session above the strong-fit role with one unknown distance. Confirmed first is the default because that role can be referred now. |
| “How do you know it works?” | **Behind the scenes → Tests** shows whether the designed behaviours hold. It does not prove real-world accuracy. |
| “Where could AI fit?” | **Limits** describes the small phrase map and the research needed. A model could suggest phrases for a person to review; explicit checks would still determine feasibility. |
| “Why was it designed this way?” | Read the [core decisions](decisions/README.md): twelve short files, one per decision. |

## If something goes wrong

Restart the Python server. If the page says the interface isn't built, rebuild the frontend (`cd frontend && npm run build`).

To check the main browser flows, keep the server running and run this from `frontend/`:

```sh
npm run check:browser
```

The **Behind the scenes → How it decided** page shows the checks for every role.
