# Demo runbook

Use this guide for a short walkthrough of the volunteer brokerage app. The results come from a live run of the engine.

## Get ready

Build the interface once, then start the server:

```sh
cd frontend
npm install
npm run build
cd ..
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The app opens empty: nothing runs until you send the request on **Tell us**, which is pre-filled with Case A. If you have been exploring, choose **Start over** in the journey strip to empty it again.

Without a local setup, present from the deployed copy at [https://intelligent-volunteer-brokerage-fro.vercel.app/](https://intelligent-volunteer-brokerage-fro.vercel.app/). It runs the same engine. Keep the local server as a fallback in case the venue's network is unreliable.

You can check the demo before presenting:

```sh
python evaluate.py
```

## Walkthrough

Use **Next** at the bottom of each page or select a page from the top navigation.

| Step | Page | What to say | What to show |
|---|---|---|---|
| – | Why it exists (About) | “This started with my own search for volunteering after moving to the UK. It is one person's starting point, not a claim about everyone.” | The principle box. |
| 1 | Tell us | “Here is Case A in the volunteer's own words. Nothing has run yet: every result follows from this request.” | Optionally open **Matches** first to show it says "Nothing to show yet". Then return, show the statement, and choose **Find matches**. |
| 2 | Heard | “The app separates must-haves, preferences and things it does not know yet.” | Show where values came from. Edit a value, then open **Compared with the case file**. The difference is how “ideally” is weighted. |
| 3 | Checked | “Roles are found from what they involve, then checked against the volunteer's needs.” | Point out a shared concept such as “one to one” and “individually”. Open **Show reasons** to inspect checks. |
| 4 | Matches | “Fit and feasibility are separate. A preference conflict does not automatically exclude a role. This is exactly what the volunteer's payload contains.” | Show a recommendation with something still to confirm. |
| 5 | Life changes | “The same volunteer's circumstances changed; the app reran the same checks.” | Choose **Apply this change**. Compare the before and after results and show the check that changed. |
| – | For coordinators (top bar) | “The coordinator sees the same run from their side, without the volunteer's own words. Each open question says who can answer it.” | Choose **Form-filling volunteer**: the distance to confirm with the organisation. Choose a ruled-out role to show its reason. Choose **Record as verified** on the clearance: only the coordinator can. Open **Ranking rule**. |
| – | Limits (About) | “These are the limits of this demonstration and the questions to research before a pilot.” | The evidence figures and research questions. |

## Questions you may be asked

| Question | Where to answer |
|---|---|
| “Is this just keyword search?” | **Behind the scenes → vs keyword search** compares the keyword baseline with the broker. |
| “How did it understand that sentence?” | **Heard** shows each interpreted value and its source. |
| “Why is a weaker fit ranked first?” | **Matches → Ranking rule** shows the selected policy and the other policy's order. |
| “How do you know it works?” | **Behind the scenes → Tests** shows whether the designed behaviours hold. It does not prove real-world accuracy. |
| “Where could AI fit?” | **Limits** describes the small phrase map and the research needed. A model could suggest phrases for a person to review; explicit checks would still determine feasibility. |
| “Why was it designed this way?” | Read the [engineering decision log](DECISIONS.md). It records decisions and later changes. |

## If something goes wrong

Restart the Python server. If the built interface is missing, the server falls back to the older page in `web/`; build the frontend to restore the current interface.

To check the main browser flows, keep the server running and run this from `frontend/`:

```sh
npm run check:browser
```

The **Behind the scenes → How it decided** page shows the checks for every role.
