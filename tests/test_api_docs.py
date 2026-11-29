"""The API documentation (docs/api/openapi.json, served with Swagger UI at /api/docs) matches
the API: every route is documented, every example runs, every error message is the real one,
and real responses match the documented schemas (decision 12).
Run with:
    python -m unittest discover tests -v
"""
import hashlib
import http.client
import json
import re
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

import app
from brokerage import BrokerageService
from brokerage.domain import CREDENTIAL_STATUSES, PERIODS, WEEK
from brokerage.ranking import POLICIES
from brokerage.schema import _validate
from brokerage.simulation import ACTIONS
from brokerage.views import AUDIENCES

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs" / "api"
SPEC = json.loads((DOCS / "openapi.json").read_text(encoding="utf-8"))
SCHEMAS = SPEC["components"]["schemas"]
SERVICE = BrokerageService()
RUN = SPEC["paths"]["/api/run"]["post"]


def schema_problems(value, name):
    out = []
    _validate(value, {"$ref": f"#/components/schemas/{name}"}, SPEC, "", out)
    return out


def refs(node):
    if isinstance(node, dict):
        if "$ref" in node:
            yield node["$ref"]
        for v in node.values():
            yield from refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from refs(v)


class SpecMatchesTheServer(unittest.TestCase):
    def test_it_is_openapi_3_1(self):
        self.assertRegex(SPEC["openapi"], r"^3\.1\.\d+$")

    def test_every_route_is_documented_and_nothing_else(self):
        served = {(p, "get") for p in app.API_GET} | {("/api/run", "post")}
        documented = {(p, m) for p, ops in SPEC["paths"].items() for m in ops}
        self.assertEqual(documented, served)

    def test_every_reference_resolves(self):
        for ref in set(refs(SPEC)):
            node = SPEC
            for part in ref[2:].split("/"):
                self.assertIn(part, node, ref)
                node = node[part]

    def test_vocabulary_matches_the_engine(self):
        self.assertEqual(SCHEMAS["Audience"]["enum"], list(AUDIENCES))
        self.assertEqual(SCHEMAS["Policy"]["enum"], list(POLICIES))
        actions = [SCHEMAS[r["$ref"].rsplit("/", 1)[1]]["properties"]["action"]["enum"][0]
                   for r in SCHEMAS["Action"]["oneOf"]]
        self.assertEqual(sorted(actions), sorted(ACTIONS))
        self.assertEqual(SCHEMAS["SetAvailabilityAction"]["properties"]["days"]["items"]["enum"], list(WEEK))
        self.assertEqual(SCHEMAS["SetAvailabilityAction"]["properties"]["periods"]["items"]["enum"], list(PERIODS))
        self.assertEqual(SCHEMAS["VerifyCredentialAction"]["properties"]["status"]["enum"], list(CREDENTIAL_STATUSES))


class PageAndServerAgreeOnTheVersion(unittest.TestCase):
    def test_api_version_is_the_same_on_both_sides(self):
        """The page refuses a server with a different API_VERSION, so the two must move together."""
        from brokerage.service import API_VERSION
        api_ts = (ROOT / "frontend" / "src" / "lib" / "api.ts").read_text(encoding="utf-8")
        page = re.search(r"export const API_VERSION = (\d+);", api_ts)
        self.assertIsNotNone(page, "API_VERSION not found in frontend/src/lib/api.ts")
        self.assertEqual(int(page.group(1)), API_VERSION)
        self.assertEqual(SERVICE.meta()["api_version"], API_VERSION)


class ExamplesAreReal(unittest.TestCase):
    def test_every_request_example_runs_and_matches_the_response_schema(self):
        examples = RUN["requestBody"]["content"]["application/json"]["examples"]
        self.assertGreaterEqual(len(examples), 5)
        for name, ex in examples.items():
            body = ex["value"]
            self.assertEqual(schema_problems(body, "RunRequest"), [], name)
            out = SERVICE.handle_run(body)
            shape = "RunViewsResponse" if "audiences" in body else "Journey"
            self.assertEqual(schema_problems(out, shape), [], name)
            journeys = out.values() if "audiences" in body else [out]
            for journey in journeys:
                self.assertEqual(len(journey["steps"]), len(body["steps"]), name)

    # The bad request behind each documented error message.
    BAD = {
        "notAnObject": [1, 2],
        "unknownPolicy": {"steps": [], "policy": "newest"},
        "unknownDay": {"steps": [{"action": "describe", "statement": "I can do weekday evenings."},
                                 {"action": "correct", "field": "days", "value": ["Monday"]}]},
        "unknownAudience": {"steps": [], "audiences": ["public"]},
        "unknownAction": {"steps": [{"action": "shout"}]},
    }

    def test_every_error_example_is_the_real_message(self):
        examples = RUN["responses"]["400"]["content"]["application/json"]["examples"]
        self.assertEqual(set(examples), set(self.BAD))
        for name, ex in examples.items():
            with self.assertRaises(ValueError, msg=name) as cm:
                SERVICE.handle_run(self.BAD[name])
            self.assertEqual(str(cm.exception), ex["value"]["error"], name)

    def test_get_responses_match_their_schemas(self):
        for path, schema in (("/api/meta", "Meta"), ("/api/evaluation", "EvaluationPanel"),
                             ("/api/evaluate", "ScenarioClaims")):
            documented = SPEC["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
            self.assertEqual(documented, {"$ref": f"#/components/schemas/{schema}"})
            self.assertEqual(schema_problems(app.API_GET[path](), schema), [], path)


class DocsAreServedLocally(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=10)
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read()
        conn.close()
        return resp.status, resp.getheader("Content-Type", ""), body

    def test_the_spec_is_served(self):
        status, ctype, body = self.get("/api/openapi.json")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        self.assertEqual(json.loads(body), SPEC)

    def test_swagger_ui_loads_only_local_files(self):
        for path in ("/api/docs", "/api/docs/"):
            status, ctype, page = self.get(path)
            self.assertEqual(status, 200, path)
            self.assertIn("text/html", ctype)
        html = page.decode("utf-8")
        self.assertNotRegex(html, r"""(src|href)=["']https?://""")   # no CDN: works offline
        for asset in re.findall(r"""(?:src|href)=["'](/api/docs/[^"']+)""", html):
            self.assertEqual(self.get(asset)[0], 200, asset)

    def test_vendored_files_match_their_recorded_hashes(self):
        vendor = DOCS / "vendor" / "swagger-ui"
        note = (vendor / "VERSION.md").read_text(encoding="utf-8")
        for name in ("swagger-ui-bundle.js", "swagger-ui.css"):
            digest = hashlib.sha256((vendor / name).read_bytes()).hexdigest()
            self.assertIn(f"| {name} | {digest} |", note)

    def test_nothing_outside_docs_api_is_reachable(self):
        for path in ("/api/docs/../../app.py", "/api/docs/%2e%2e/%2e%2e/app.py", "/api/docs/vendor/swagger-ui/LICENSE"):
            self.assertEqual(self.get(path)[0], 404, path)


if __name__ == "__main__":
    unittest.main()
