#!/bin/sh
# Vercel's build step (vercel.json "buildCommand"; decision 12). Also runs locally.
# 1. Build the static pages, exactly as `python app.py` serves them (frontend/out).
# 2. Put the API documentation beside them, at the paths app.py uses:
#      /api/docs (and /api/docs/)  Swagger UI      /api/openapi.json  the spec
#    The API itself is served by the Python functions in api/.
set -e
cd "$(dirname "$0")/.."

npm --prefix frontend run build

out=frontend/out/api
mkdir -p "$out/docs"
cp -R docs/api/vendor "$out/docs/"
cp docs/api/index.html "$out/docs/index.html"   # /api/docs/
cp docs/api/index.html "$out/docs.html"         # /api/docs (cleanUrls serves docs.html)
cp docs/api/openapi.json "$out/openapi.json"    # /api/openapi.json
echo "vercel-build: pages and API docs in frontend/out"
