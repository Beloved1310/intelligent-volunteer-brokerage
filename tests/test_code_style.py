"""Code style the repository keeps: no line of code longer than MAX_LINE characters.

A long line is usually several things written as one. Split it, or pull the repeated part into a
small reusable function or component (frontend/src/components/ui/ holds the shared ones).
Run with:
    python -m unittest discover tests -v
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINE = 120

# Where the code lives, and which kinds of file count as code.
SOURCES = {
    ".": ("*.py",),
    "brokerage": ("*.py",),
    "api": ("*.py",),
    "scripts": ("*.py",),
    "tests": ("*.py",),
    "frontend/src": ("**/*.ts", "**/*.tsx"),
    "frontend/scripts": ("*.mjs",),
}
# SVG drawings: shapes and path data, not logic. Their code lines are kept short by hand.
DRAWINGS = {"frontend/src/components/ui/CommunityIllustration.tsx", "frontend/src/components/ui/icons.tsx"}


def code_files():
    for folder, patterns in SOURCES.items():
        for pattern in patterns:
            for path in sorted((ROOT / folder).glob(pattern)):
                rel = path.relative_to(ROOT).as_posix()
                if path.is_file() and rel not in DRAWINGS and "node_modules" not in rel:
                    yield rel, path


class LineLength(unittest.TestCase):
    def test_no_line_of_code_is_too_long(self):
        long_lines = [f"{rel}:{n} ({len(line)} characters)"
                      for rel, path in code_files()
                      for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
                      if len(line) > MAX_LINE]
        self.assertEqual(long_lines, [], f"Lines over {MAX_LINE} characters; split them or extract "
                                         f"a reusable piece:\n" + "\n".join(long_lines))

    def test_it_reads_the_code_it_should(self):
        rels = {rel for rel, _ in code_files()}
        for expected in ("brokerage/pipeline.py", "app.py", "frontend/src/lib/types.ts",
                         "frontend/src/features/coordinator/CoordinatorView.tsx",
                         "frontend/scripts/browser-check.mjs"):
            self.assertIn(expected, rels)


if __name__ == "__main__":
    unittest.main()
