# 12 · Validated JSON data, and one deployment

## Context

The prototype needs simple data files and a clear deployment path. A misspelled field once looked like a missing value, hiding the error.

## Decision

- **Store data in JSON**, separate from rules. Phrases and policies can change without code changes.
- **Validate cases and listings** against JSON Schemas. Invalid fields fail at load time with a clear error.
- **Use `CatalogueSource`** as the connection point for real TeamKinetic data.
- **Skip database, cache and queue.** The prototype is small, and a run takes about a millisecond.
- **Document the API** with OpenAPI and Swagger UI at `/api/docs`. Tests compare the docs with the running server.
- **Deploy one Vercel project** for the pages, API and docs. Each Python route uses the same request handler.

## Knowledge graph and open data: designed for, not built

The brief mentions both, but seven fictional listings do not need them (see 01). The data model could support either without changing the checks.

- **Knowledge graph:** Volunteers, roles and concepts can be nodes, and matches can link them with evidence. The concept map could use SKOS (`skos:Concept`, `skos:altLabel`), and attribute sources could use PROV-O (`prov:wasDerivedFrom`). A graph store could connect through `CatalogueSource` and the concept-map loader.
- **Open data (ODI).** The ODI, Do IT and TeamKinetic published a volunteering data standard for DCMS in 2026: the Volunteering and Social Action Ontology (standard.volunteeringdata.io). It describes opportunities as linked data, published as JSON-LD: an Organisation runs Activities, an Activity has Roles and Sessions, and a Session has a Location and a Time. The listings here map onto it:

  | Current data | Volunteering data standard |
  |---|---|
  | title and activity text | Activity and Role `title`, `description` |
  | days and time of day | Session `time`, using its day-and-time slots such as `MondayAfternoon` |
  | online or in person | Role `allowsRemoteParticipation` |
  | venue | Session `location` (address, latitude, longitude). The distance is computed for each volunteer and never published |
  | requirements | Role `requirement`, from its Requirement taxonomy, which includes `DBSCheck` |

  To agree with TeamKinetic before mapping, not to assume:
  - Whether `DBSCheck` means the same as this prototype's "verified safeguarding clearance".
  - How a role offered both online and in person is told apart from one offered only online, since remote participation is one yes or no.
  - Whether the activity concepts here (tutoring, digital support, and so on) belong in the standard's Skill or Cause taxonomies.

  Only role data would be published. Volunteer needs and statements stay private (see 08) and are never part of an open feed, nor are a listing's restricted organisational details.

## Alternatives

- **YAML, CSV or SQLite.** YAML needs a third-party parser and can turn `no` into `false`. CSV can't hold the nested records. A database isn't needed for seven records.

## Consequences

- The deployment is public with no sign-in, which is acceptable only because the data is fictional.

## In the code

`brokerage/schema.py`, `brokerage/catalogue.py` (`CatalogueSource`: where a graph or open-data source plugs in), `brokerage/concepts.py` (`ConceptMap`: where a SKOS vocabulary would load), `data/schemas/`, `docs/api/`, `vercel.json`, `api/`.
