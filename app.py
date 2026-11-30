#!/usr/bin/env python3
"""Serve the interface and API through BrokerageService."""
import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from brokerage import BrokerageService

ROOT = Path(__file__).resolve().parent
NEXT_BUILD = ROOT / "frontend" / "out"
API_DOCS = ROOT / "docs" / "api"          # the OpenAPI spec and a pinned, local Swagger UI (decision 12)
DOCS_PREFIX = "/api/docs"
MAX_BODY = 200_000   # bytes. A journey is a few kilobytes
SERVICE = BrokerageService()
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                ".css": "text/css; charset=utf-8", ".txt": "text/plain; charset=utf-8",
                ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml",
                ".ico": "image/x-icon", ".png": "image/png", ".woff2": "font/woff2",
                ".pdf": "application/pdf"}

# GET endpoints: path -> what to return. POST /api/run is the only write-shaped call.
API_GET = {
    "/api/meta": SERVICE.meta,
    "/api/evaluate": SERVICE.evaluate,
    "/api/evaluation": SERVICE.evaluation_panel,
    "/api/heldout": SERVICE.heldout_comparison,
}


# Shown for page requests when the interface hasn't been built. The API still works.
NOT_BUILT = (b"<!doctype html><meta charset='utf-8'><title>Volunteer Broker</title>"
             b"<p>The interface isn't built yet. Run <code>cd frontend &amp;&amp; npm install &amp;&amp; "
             b"npm run build</code>, then reload. The API is running: see <a href='/api/docs'>/api/docs</a>.</p>")


def interface_built() -> bool:
    return (NEXT_BUILD / "index.html").is_file()


def resolve_static(root: Path, url_path: str):
    """Resolve a URL to an allowed file under root. Reject paths outside it."""
    name = urlsplit(url_path).path.strip("/") or "index.html"
    base = root.resolve()
    for candidate in (name, f"{name}.html", f"{name}/index.html"):
        target = (root / candidate).resolve()
        if base in target.parents and target.is_file() and target.suffix in STATIC_TYPES:
            return target
    return None


class BadRequest(Exception):
    def __init__(self, status: HTTPStatus, message: str):
        super().__init__(message)
        self.status = status


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, obj):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in API_GET:
            return self._json(HTTPStatus.OK, API_GET[path]())
        if path == "/api/openapi.json":
            return self._send(HTTPStatus.OK, (API_DOCS / "openapi.json").read_bytes(), STATIC_TYPES[".json"])
        if path == DOCS_PREFIX or path.startswith(DOCS_PREFIX + "/"):
            return self._send_docs(path[len(DOCS_PREFIX):])
        if not interface_built():
            return self._send(HTTPStatus.SERVICE_UNAVAILABLE, NOT_BUILT, STATIC_TYPES[".html"])
        root = NEXT_BUILD
        target = resolve_static(root, path)
        if target is not None:
            return self._send(HTTPStatus.OK, target.read_bytes(), STATIC_TYPES[target.suffix])
        missing = root / "404.html"
        if missing.is_file():
            return self._send(HTTPStatus.NOT_FOUND, missing.read_bytes(), STATIC_TYPES[".html"])
        return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def _send_docs(self, rest: str):
        """Swagger UI and its files, from docs/api/ only, and nothing outside it is reachable."""
        target = resolve_static(API_DOCS, rest)
        if target is None:
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        return self._send(HTTPStatus.OK, target.read_bytes(), STATIC_TYPES[target.suffix])

    def do_POST(self):
        if urlsplit(self.path).path != "/api/run":
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        try:
            return self._json(HTTPStatus.OK, SERVICE.handle_run(self._read_json()))
        except BadRequest as e:
            return self._json(e.status, {"error": str(e)})
        except (ValueError, KeyError, TypeError, RuntimeError) as e:
            # A malformed journey or record. The message names what was wrong. No traceback.
            return self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise BadRequest(HTTPStatus.BAD_REQUEST, "Content-Length must be a number")
        if length < 0:
            raise BadRequest(HTTPStatus.BAD_REQUEST, "Content-Length must not be negative")
        if length > MAX_BODY:
            raise BadRequest(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request too large")
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise BadRequest(HTTPStatus.BAD_REQUEST, "The request body is not valid JSON")

    def log_message(self, fmt, *args):  # privacy: never write requests (which carry statements) to logs
        pass


def main():
    ap = argparse.ArgumentParser(description="Run the brokerage simulation interface.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args()
    server = ThreadingHTTPServer((a.host, a.port), Handler)
    ui = "interface built" if interface_built() else "interface not built: run npm run build in frontend/"
    print(f"Brokerage simulation running at http://{a.host}:{a.port}  [{ui}]  (Ctrl+C to stop)")
    print(f"API documentation (Swagger UI): http://{a.host}:{a.port}{DOCS_PREFIX}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
