# Deploying to Vercel

Deploy the pages, API and API docs together as one Vercel project. The production app is [here](https://intelligent-volunteer-brokerage-fro.vercel.app/).

1. In Vercel, choose **Add New → Project** and import this repository.
2. Keep **Root Directory** set to the repository root. [vercel.json](../vercel.json) supplies the other settings.
3. Deploy. Later GitHub pushes trigger new deployments and branch preview links.

After a deploy, open these to check it:

- [`/`](https://intelligent-volunteer-brokerage-fro.vercel.app/) — open **Volunteer request** and choose **Find matches**.
- [`/api/docs`](https://intelligent-volunteer-brokerage-fro.vercel.app/api/docs) — API documentation.
- [`/api/meta`](https://intelligent-volunteer-brokerage-fro.vercel.app/api/meta) — engine data as JSON.

## How it fits together

| Part | Locally (`python app.py`) | On Vercel |
|---|---|---|
| Pages | `frontend/out`, served by `app.py` | The same `frontend/out`, served as static files |
| API | `app.py` | One Python function per route in [api/](../api/), each using `app.py`'s request handler |
| API docs | `app.py` serves `docs/api/` | Copied beside the pages by [scripts/vercel-build.sh](../scripts/vercel-build.sh) |

Build the Vercel output locally with `sh scripts/vercel-build.sh`. `tests/test_deploy.py` checks the API routes and Swagger docs in the build.

## Before you share the link

- **Public access:** There is no sign-in. Use fictional data only; do not enter real volunteer details.
- **Vercel plan:** The free plan is for personal, non-commercial use. Use Pro for TeamKinetic work.
- **Logs:** The app does not store requests. Vercel logs request metadata, such as paths and status codes, but not request bodies.
