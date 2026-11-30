# 08 · Each audience gets its own payload, shaped on the server

## Context

Volunteers should not see internal concepts, weights or IDs. Coordinators should not see the volunteer's original statement. Reviewers need the full detail.

## Decision

- The server creates separate **volunteer**, **coordinator** and **panel** payloads.
  - *Volunteer:* what the app understood, what is uncertain, up to three suggestions and next steps.
  - *Coordinator:* interpreted needs, checks, follow-up questions and ruled-out roles, without the original statement. After a change, an `update` gives one line saying what changed (about the volunteer, not to them) and tags each moved role with where it stood before ("was 1st"). The list itself shows the new order and reasons, so they are not repeated.
  - *Panel:* all details, including the decision trace and evidence layers.
- Each page reads its audience's payload. Only the coordinator page can verify a credential.
- **Restricted organisational details** (venue, contact, internal notes) sit in a listing's optional `restricted` part, outside the record. No rule reads them, and only the coordinator payload carries them: never the volunteer's, the panel's, `/api/meta`, or an open-data feed.

## Alternatives

- **One full payload filtered in the browser.** This would not protect the data from the client.

## Consequences

- **Audiences are not secured.** There is no sign-in, so requests can choose an audience and ask for all three payloads. This is acceptable for fictional data. A production system must link audiences to signed-in roles.
- Tests check that coordinator data omits the volunteer's words and volunteer data omits internal details.

## In the code

`brokerage/views.py` (`present`), `brokerage/simulation.py` (`Step.to_dict`), `brokerage/changes.py` (`coordinator_update`), `frontend/src/features/coordinator/ChangeNotice.tsx`, `tests/test_story.py` (`CoordinatorUpdate`), `tests/test_nfr.py` (`NFR12_Privacy`, `NFR13_Usability`), `tests/test_listing_data.py` (`RestrictedDetailsReachCoordinatorsOnly`).
