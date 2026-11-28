"""Data-file schemas (D-80): the supplied files pass, bad files fail with every problem named,
and the schemas cannot drift from the engine's vocabulary.
Run with:
    python -m unittest discover tests -v
"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from brokerage.cases import CASE_FILES, load_case, validate_case
from brokerage.domain import CREDENTIAL_STATUSES, PERIODS, WEEK
from brokerage.knowledge import DATA, JsonCatalogue, load_raw_catalogue, parse_opportunity
from brokerage.schema import SCHEMAS, SchemaError, _check_keywords, load_schema, problems

ROOT = Path(__file__).resolve().parent.parent


class SuppliedFilesMatchTheirSchemas(unittest.TestCase):
    def test_cases(self):
        for key, path in CASE_FILES.items():
            self.assertEqual(problems(json.loads(path.read_text(encoding="utf-8")), "case"), [], key)

    def test_catalogue(self):
        data = json.loads((DATA / "opportunities.json").read_text(encoding="utf-8"))
        self.assertEqual(problems(data, "opportunities"), [])

    def test_schema_pointers_resolve(self):
        """The $schema key in each data file names a schema that exists, for editors."""
        for name in ("case_a", "case_b", "opportunities"):
            data = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
            self.assertTrue((DATA / data["$schema"]).resolve().is_file(), name)

    def test_extra_evaluation_records(self):
        spec = json.loads((DATA / "evaluation_tests.json").read_text(encoding="utf-8"))
        for test in spec["tests"]:
            for record in test.get("extra_opportunities", []):
                self.assertEqual(problems(record, "opportunities", "opportunity"), [], record["id"])


class BadCasesAreRefused(unittest.TestCase):
    def setUp(self):
        self.case = load_case("A")

    def refused(self, *words):
        with self.assertRaises(SchemaError) as cm:
            validate_case(self.case, "test case")
        for w in words:
            self.assertIn(w, str(cm.exception))
        return cm.exception

    def test_misspelt_field_is_not_read_as_missing(self):
        self.case["requirements"]["max_distance"] = 3
        self.refused("requirements.max_distance", "unknown field", "max_distance_miles")

    def test_unknown_day(self):
        self.case["requirements"]["days"] = ["Monday"]
        self.refused("requirements.days[0]", "'Monday'")

    def test_bad_distance(self):
        for bad in (-1, "three", float("nan")):
            self.case["requirements"]["max_distance_miles"] = bad
            self.refused("max_distance_miles")

    def test_null_distance_means_not_stated(self):
        self.case["requirements"]["max_distance_miles"] = None
        validate_case(self.case)

    def test_zero_weight_is_refused_not_dropped(self):
        self.case["preferences"]["one_to_one"] = 0
        self.refused("preferences.one_to_one", "above 0")

    def test_unknown_credential_status(self):
        self.case["credentials"]["safeguarding_clearance"] = "probably"
        self.refused("credentials.safeguarding_clearance")

    def test_every_problem_is_reported_at_once(self):
        del self.case["statement"]
        self.case["requirements"]["modes"] = ["online", "online"]
        self.assertEqual(len(self.refused("statement: is required", "repeated").problems), 2)

    def test_notes_are_allowed_anywhere_but_must_be_text(self):
        self.case["_comment"] = "a note"
        self.case["preferences"]["_note"] = "another"
        validate_case(self.case)
        self.case["_comment"] = 3
        self.refused("_comment")

    def test_run_py_reports_a_bad_override_in_one_line(self):
        r = subprocess.run([sys.executable, str(ROOT / "run.py"), str(CASE_FILES["A"]),
                            "--set", "requirements.days=[\"Monday\"]"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("requirements.days[0]", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class BadCataloguesAreRefused(unittest.TestCase):
    def write(self, data):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "opps.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        return JsonCatalogue(p)

    def test_misspelt_record_field(self):
        raw = load_raw_catalogue()
        raw[0]["record"]["when_were"] = raw[0]["record"].pop("when_where")
        with self.assertRaises(SchemaError) as cm:
            self.write({"opportunities": raw}).load()
        self.assertIn("opportunities[0].record.when_were", str(cm.exception))

    def test_repeated_ids(self):
        raw = load_raw_catalogue()
        raw.append(copy.deepcopy(raw[0]))
        with self.assertRaises(SchemaError) as cm:
            self.write({"opportunities": raw}).load()
        self.assertIn(raw[0]["id"], str(cm.exception))

    def test_single_record_is_checked_too(self):
        """Records sent with a request (extra_opportunities) go through parse_opportunity."""
        with self.assertRaises(SchemaError):
            parse_opportunity({"id": "x", "title": "X", "record": {"involves": ""}})


class SchemasMatchTheEngine(unittest.TestCase):
    def test_enums_match_domain_vocabulary(self):
        case = load_schema("case")["properties"]
        req = case["requirements"]["properties"]
        self.assertEqual(tuple(req["days"]["items"]["enum"]), WEEK)
        self.assertEqual(tuple(req["periods"]["items"]["enum"]), PERIODS)
        self.assertEqual(tuple(case["credentials"]["additionalProperties"]["enum"]),
                         CREDENTIAL_STATUSES)
        structured = load_schema("opportunities")["$defs"]["opportunity"]["properties"]["structured"]
        self.assertEqual(tuple(structured["properties"]["day"]["enum"]), WEEK + (None,))
        self.assertEqual(tuple(structured["properties"]["period"]["enum"]), PERIODS + (None,))

    def test_every_schema_uses_only_supported_keywords(self):
        for path in SCHEMAS.glob("*.schema.json"):
            load_schema(path.name.removesuffix(".schema.json"))

    def test_an_unsupported_keyword_is_refused_not_ignored(self):
        with self.assertRaises(ValueError) as cm:
            _check_keywords({"type": "object", "properties": {"x": {"maxLength": 3}}}, "test")
        self.assertIn("maxLength", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
