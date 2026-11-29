"""Shared test inputs and a local test server, defined once so test files cannot drift apart.
The supplied cases are read from their case files (data/case_a.json, data/case_b.json), never copied.
Not a test module: unittest discovery only collects files named test_*.py.
"""
import http.client
import threading
from http.server import ThreadingHTTPServer

import app
from brokerage.cases import load_case

CASE_A = load_case("A")["statement"]
CASE_B = load_case("B")["statement"]
# Case A plus a genuine wish for language practice, so Conversation partner is really relevant.
WITH_ENGLISH = CASE_A + " I'd also enjoy helping someone practise their English."
# A volunteer who asks for reading with young people and is unsure about their clearance.
READING_UNSURE = ("I'd like to help a young person with their reading, one to one. I can only volunteer on "
                  "weekday evenings, in person, and I can't travel more than three miles. I don't know if my "
                  "safeguarding clearance is valid for a new role.")


class LocalServer:
    """Mixin for a TestCase: serves app.Handler on a free port for the whole class."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        super().tearDownClass()

    def send(self, method, path, body=None, headers=None):
        """Returns (status, headers, body bytes)."""
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=10)
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        data = resp.read()
        conn.close()
        return resp.status, resp.headers, data
