# 12 · Validated JSON data, and one deployment

## Context

The prototype needs simple data files and a clear deployment path. A misspelled field once looked like a missing value, hiding the error.

## Decision

- **Store data in JSON**, separate from rules. Phrases and policies can change without code changes.
- **Validate cases and listings** against JSON Schemas. Invalid fields fail at load time with a clear error.
- **Use `CatalogueSource`** as the connection point for real TeamKinetic data.
- **Skip database, cache and queue.** The prototype is small; a run takes about a millisecond.
- **Document the API** with OpenAPI and Swagger UI at `/api/docs`. Tests compare the docs with the running server.
- **Deploy one Vercel project** for the pages, API and docs. Each Python route uses the same request handler.

## Knowledge graph and open data: designed for, not built

The brief mentions both, but seven fictional listings do not need them (see 01). The data model could support either without changing the checks.

- **Knowledge graph:** Volunteers, roles and concepts can be nodes; matches can link them with evidence. The concept map could use SKOS (`skos:Concept`, `skos:altLabel`); attribute sources could use PROV-O (`prov:wasDerivedFrom`). A graph store could connect through `CatalogueSource` and the concept-map loader.
- **Open data (ODI).** OpenActive, the open standard for activity opportunities stewarded by the ODI, publishes schema.org data as JSON-LD. Its mapping:

  | Current data | OpenActive |
  |---|---|
  | title and activity text | `name`, `description` |
  | day and time | `startDate` or `eventSchedule` on a session |
  | venue | `location` (a `Place`); the distance is computed for each volunteer and never published |
  | activity concepts | the OpenActive Activity List, itself a SKOS concept scheme |

  The mapping has three gaps that need extensions:
  - OpenActive describes activity sessions, not volunteer roles. Volunteers appear only as a session's `contributor`.
  - It requires a location and has no online mode. Online roles would need schema.org's `eventAttendanceMode`.
  - It has `ageRange` and `level`, but no field for safeguarding or other checks.

  Only role data would be published. Volunteer needs and statements stay private (see 08) and are never part of an open feed, nor are a listing's restricted organisational details.

## Alternatives

- **YAML, CSV or SQLite.** YAML needs a third-party parser and can turn `no` into `false`; CSV can't hold the nested records; a database isn't needed for seven records.

## Consequences

- The deployment is public with no sign-in, which is acceptable only because the data is fictional.

## In the code

`brokerage/schema.py`, `brokerage/catalogue.py` (`CatalogueSource`: where a graph or open-data source plugs in), `brokerage/concepts.py` (`ConceptMap`: where a SKOS vocabulary would load), `data/schemas/`, `docs/api/`, `vercel.json`, `api/`.
