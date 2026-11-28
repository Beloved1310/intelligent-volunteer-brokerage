#!/usr/bin/env python3
"""Presentation layer: a local web app over the brokerage service.

    python app.py            # then open http://127.0.0.1:8000
    python app.py --port 8080

Standard library only. The server holds no state and no matching logic. It talks
to the engine only through brokerage.BrokerageService (NFR5): the page sends the
journey so far (a list of actions) plus the audiences it needs (volunteer,
coordinator, panel), and gets back each audience's payload, shaped separately so
each contains only what that audience should see (NFR12, NFR13).
Nothing is logged or stored (NFR12).
"""
import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from brokerage import BrokerageService

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
SERVICE = BrokerageService()
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                ".css": "text/css; charset=utf-8"}
MAX_BODY = 200_000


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
        if self.path == "/api/meta":
            return self._json(HTTPStatus.OK, SERVICE.meta())
        if self.path == "/api/evaluate":
            return self._json(HTTPStatus.OK, SERVICE.evaluate())
        if self.path == "/api/evaluation":
            return self._json(HTTPStatus.OK, SERVICE.evaluation_panel())
        name = "index.html" if self.path in ("/", "/index.html") else self.path.lstrip("/")
        target = (WEB / name).resolve()
        if WEB not in target.parents or not target.is_file() or target.suffix not in STATIC_TYPES:
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        self._send(HTTPStatus.OK, target.read_bytes(), STATIC_TYPES[target.suffix])

    def do_POST(self):
        if self.path != "/api/run":
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "request too large"})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            steps, policy = body.get("steps", []), body.get("policy")
            extra = {"policy": policy} if policy else {}
            if "audiences" in body:   # one replay, each audience's payload shaped separately
                extra["extra_opportunities"] = body.get("extra_opportunities")
                return self._json(HTTPStatus.OK,
                                  SERVICE.run_views(steps, tuple(body["audiences"]), **extra))
            return self._json(HTTPStatus.OK,
                              SERVICE.run(steps, body.get("audience", "panel"), **extra))
        except (ValueError, KeyError, TypeError, RuntimeError) as e:
            return self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})

    def log_message(self, fmt, *args):  # privacy: never write requests (which carry statements) to logs
        pass


def main():
    ap = argparse.ArgumentParser(description="Run the brokerage simulation interface.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args()
    server = ThreadingHTTPServer((a.host, a.port), Handler)
    print(f"Brokerage simulation running at http://{a.host}:{a.port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
