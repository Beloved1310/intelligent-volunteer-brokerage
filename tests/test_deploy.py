"""The Vercel deployment (decision 12): one project serving the static pages, the API docs and one
Python function per API route. These tests keep the deployment files in step with app.py.
Run with:
    python -m unittest discover tests -v
"""
import ast
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import app

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "api"
VERCEL = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
BUILD = (ROOT / "scripts" / "vercel-build.sh").read_text(encoding="utf-8")
ROUTES = sorted(set(app.API_GET) | {"/api/run"})


class EveryRouteHasAFunction(unittest.TestCase):
    def test_one_file_per_route_and_nothing_else(self):
        """Vercel turns every api/*.py into a function, so a helper module there would be one too."""
        files = sorted(f"/api/{p.stem}" for p in API_DIR.glob("*.py"))
        self.assertEqual(files, ROUTES)

    def test_each_function_is_app_handler_and_nothing_more(self):
        for path in API_DIR.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertEqual(imports - {"pathlib"}, {"app"}, path.name)   # no logic, no engine imports
            classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
            self.assertEqual([c.name for c in classes], ["handler"], path.name)
            self.assertEqual([b.id for b in classes[0].bases], ["Handler"], path.name)

    def test_each_function_loads_from_a_clean_process(self):
        """Run from another folder with an isolated interpreter, so only the file's own path setup counts."""
        probe = ("import importlib.util, sys; s = importlib.util.spec_from_file_location('f', sys.argv[1]); "
                 "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                 "import app; print(issubclass(m.handler, app.Handler))")
        with tempfile.TemporaryDirectory() as elsewhere:
            for path in API_DIR.glob("*.py"):
                r = subprocess.run([sys.executable, "-I", "-c", probe, str(path)], cwd=elsewhere,
                                   capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, f"{path.name}: {r.stderr}")
                self.assertEqual(r.stdout.strip(), "True", path.name)


class VercelConfig(unittest.TestCase):
    def test_the_static_pages_are_the_same_export_app_py_serves(self):
        self.assertIsNone(VERCEL["framework"])
        self.assertEqual(VERCEL["outputDirectory"], "frontend/out")
        self.assertEqual(ROOT / VERCEL["outputDirectory"], app.NEXT_BUILD)
        self.assertTrue(VERCEL["cleanUrls"])   # /checked -> checked.html, as app.py does

    def test_only_the_frontend_is_installed(self):
        self.assertEqual(VERCEL["installCommand"], "npm --prefix frontend ci")   # not the root git hooks

    def test_functions_bundle_what_the_engine_reads(self):
        fn = VERCEL["functions"]["api/*.py"]
        for needed in ("app.py", "brokerage/**", "data/**"):
            self.assertIn(needed, fn["includeFiles"])
        for heavy in ("frontend/**", "node_modules/**"):
            self.assertIn(heavy, fn["excludeFiles"])

    def test_python_version_is_one_vercel_offers(self):
        version = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
        self.assertIn(version, {"3.12", "3.13", "3.14"})


class DocsArePublishedWhereThePageLooks(unittest.TestCase):
    def test_the_build_copies_the_docs_to_the_paths_app_py_uses(self):
        self.assertEqual(VERCEL["buildCommand"], "sh scripts/vercel-build.sh")
        page = (ROOT / "docs" / "api" / "index.html").read_text(encoding="utf-8")
        # Every local URL the Swagger page loads, and the page itself, must be in the static output.
        wanted = (set(re.findall(r"""(?:src|href)=["'](/api/[^"']+)""", page))
                  | set(re.findall(r'url: "(/api/[^"]+)"', page)))
        self.assertTrue(wanted)
        copies = {"/api/docs/vendor/": '"$out/docs/"', "/api/openapi.json": '"$out/openapi.json"'}
        for url in wanted:
            prefix = next(p for p in copies if url.startswith(p))
            self.assertIn(copies[prefix], BUILD, url)
        self.assertIn('"$out/docs.html"', BUILD)          # /api/docs
        self.assertIn('"$out/docs/index.html"', BUILD)    # /api/docs/


if __name__ == "__main__":
    unittest.main()
