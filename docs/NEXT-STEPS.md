# Next steps

This prototype shows that the matching logic behaves as designed on seven fictional roles. It does not show that it matches real people well. This page sets out what comes next in two stages:

1. **Prototype to pilot:** what to build and learn so coordinators can try it on real listings.
2. **Pilot to production:** what it needs to run as part of TeamKinetic for every organisation.

Each step says what to do, why, and how you would know it's done. The order matters: each stage depends on the one before it.

---

## Part 1 · Prototype to pilot

The aim is a **shortlist for coordinators, used alongside TeamKinetic's existing search**. It applies the hard checks, gives a reason for each role, and lists what to confirm before a referral. Volunteers don't see it yet.

### 1. Check what real listings can support

- **Do:** With TeamKinetic staff, audit about 200 real listings. For each check (day, time, online or in person, distance, requirements), count how often the listing states it clearly, buries it in free text, or leaves it out.
- **Why:** The rules can only be as reliable as the listings. If most listings leave out distance, the distance check will mostly say "unknown" and coordinators will stop reading it.
- **Done when:** You know which checks can stay as rules and which must go to the coordinator.

### 2. Load real listings without hiding what's missing

- **Do:** Write a TeamKinetic catalogue source. It's a class with a `load()` method, the same shape as the one in [brokerage/catalogue.py](../brokerage/catalogue.py), so the rules don't change. Keep the three labels on every field: *the record says*, *derived*, *not recorded*.
- **Why:** Real data is messy. A gap must stay a gap, never quietly become a pass.
- **Done when:** Real listings load, pass the schema checks, and every missing field shows as "not recorded".

### 3. Ask for missing facts when a listing is written

- **Do:** In TeamKinetic's listing form, prompt for the fields that most often block referrals (from step 1), such as distance or venue, whether it's online or in person, and safeguarding requirements.
- **Why:** Fixing the gap at the source is cheaper than checking it on every referral.
- **Done when:** The share of new listings with missing key fields is falling month on month.

### 4. Remember what coordinators confirm

- **Do:** Save each confirmation a coordinator makes, such as "clearance verified" or "venue is 2 miles away", along with who confirmed it and when.
- **Why:** Today a confirmation lasts only for one session in one browser. It should not need asking twice.
- **Done when:** A confirmed fact carries over to the volunteer's next search and shows who confirmed it.

### 5. Fix the known reading limit

- **Do:** Read days and times as pairs, so "Monday mornings and Friday evenings" means just those two slots, not every combination of the days and times mentioned.
- **Why:** At the moment this can let a role pass the time check when it shouldn't.
- **Done when:** A test with that sentence passes.

### 6. Grow the phrase map with people in the loop

- **Do:** Let the embedding model suggest new phrases. A person reviews each one before it's added to [data/concepts.json](../data/concepts.json). Coordinators may see the model's suggested roles, labelled as suggestions, but only the rules make recommendations.
- **Why:** On held-out statements, the model found more relevant roles than the phrase map did. Its suggestions still need checking before they're trusted.
- **Done when:** The phrase map finds more of the roles in the held-out set, and every phrase added has a named reviewer.

### 7. Test against coordinators' judgement

- **Do:** Ask three coordinators to label 30 real pairs of a volunteer statement and a listing, without seeing the system's answer. Compare their labels with its verdicts. Show them both ranking orders on the same cases.
- **Why:** The current tests were written by the same person who wrote the rules. This is the first independent check, and it settles the Case B ranking trade-off on evidence.
- **Done when:** You know where the system and coordinators agree, where they don't, and which ranking order coordinators act on.

### 8. Run the pilot and measure it

- **Do:** Give the shortlist to a few coordinators alongside current search. Track:
  - how many flagged checks are resolved before the volunteer is contacted, and how long that takes;
  - referrals that later fail on a fact, split by whether the system had flagged it;
  - how many new listings are missing key fields.
- **Why:** A flag only helps if someone acts on it. These numbers show whether unknowns are being resolved, not just raised.
- **Done when:** You have numbers to compare against today's process.

**Not in the pilot:** recommendations sent straight to volunteers, the conversational assistant, the knowledge graph, learned ranking and open data exchange. Each waits for pilot evidence.

---

## Part 2 · Pilot to production

The aim is a service TeamKinetic can run, maintain and improve after the KTP ends. The matching rules stay the same. What changes is everything around them.

### 1. Sign-in and permissions

- **Do:** Use TeamKinetic's existing accounts. The server works out who is asking (volunteer, coordinator or admin) and returns only that view.
- **Why:** Today the request itself says which view it wants, and there's no sign-in. That's acceptable only because the data is fictional.
- **Done when:** A volunteer can't get the coordinator view, and only a coordinator can mark a clearance as verified.

### 2. Personal data and privacy

- **Do:** Treat volunteer statements as personal data under UK GDPR. Complete a data protection impact assessment, set how long data is kept, and let volunteers see and delete theirs. Store volunteer data apart from listings and from organisations' restricted data.
- **Why:** Statements can reveal health, background checks or circumstances. Only listing data should ever be shared or published.
- **Done when:** TeamKinetic's data protection lead has signed off the impact assessment.

### 3. Real distances

- **Do:** Work out distance from the volunteer's postcode and the venue's location, instead of reading a distance typed into the listing. Never publish or share the volunteer's location.
- **Why:** In the brief's records, distance is measured from one volunteer. Real listings have a venue, and every volunteer lives somewhere different.
- **Done when:** The distance check uses computed distances, and a listing with no venue still comes back as "unknown".

### 4. A database and an audit trail

- **Do:** Store journeys, confirmations and referrals in a database. Record which version of the phrase map and ranking policy produced each recommendation.
- **Why:** If a referral is questioned later, you need to replay exactly why it was made. The engine already treats a journey as a list of steps that can be replayed (decision 09). This makes that replay permanent.
- **Done when:** Any past recommendation can be shown again with the rules that produced it.

### 5. Handling thousands of listings

- **Do:** Filter by the cheap hard checks first (region, day, time, online or in person) using database indexes. Then check relevance on what's left. Set a time limit for each search, for example under half a second.
- **Why:** Today every run checks all seven roles one by one. That won't work at thousands.
- **Done when:** A load test on a realistic catalogue meets the time limit.

### 6. Automated checks on every change

- **Do:** Run the existing checks in CI on every pull request: the unit tests, `python evaluate.py`, the frontend type check and the browser check. Today they run only in local Git hooks. Add dependency scanning.
- **Why:** The team must be able to change rules safely after the KTP ends.
- **Done when:** A pull request that breaks a check can't be merged.

### 7. Running it reliably

- **Do:** Host it on TeamKinetic's infrastructure or a paid plan (the current Vercel plan is free and non-commercial). Add error tracking, uptime alerts, backups and rate limits. Keep the existing rule: logs never contain what volunteers wrote.
- **Why:** Coordinators will rely on it day to day.
- **Done when:** There's an on-call owner, alerts reach them, and a backup has been restored in a test.

### 8. Who can change the rules

- **Do:** Decide who may edit the phrase map and the ranking policy, and require a review for each change. Run the held-out evaluation before any change goes live.
- **Why:** These two files decide what volunteers are offered. A careless edit could send people to roles they can't do.
- **Done when:** Every rule change has a reviewer, a recorded reason and a passing evaluation.

### 9. Accessibility and plain language

- **Do:** Audit the pages against WCAG 2.2 AA. Test the wording with volunteers and coordinators, including people who don't use computers much.
- **Why:** The service is for the public, and some of the people it helps are getting online for the first time.
- **Done when:** The audit passes, and test users can say in their own words why each role was suggested.

### 10. Handover

- **Do:** Write runbooks for operating the service and changing the rules, train TeamKinetic staff, and hand over ownership of the code and data.
- **Why:** The KTP aims to leave TeamKinetic able to evaluate and improve the service on its own.
- **Done when:** TeamKinetic staff have made and shipped a rule change without help.

### Later, once production is stable

- **Recommendations sent to volunteers**, once coordinators trust the shortlist.
- **Conversational assistant** that calls the matching service as a tool. The conversation is not the matching logic, and it hands decisions back to a person.
- **Knowledge graph:** the phrase map already fits a SKOS concept scheme (decision 12).
- **Open data:** listings published in the ODI's OpenActive format. It needs an extension for volunteer roles and safeguarding checks, and volunteers' own data is never included.
- **Learned ranking**, only once there are real outcome data to learn from.
