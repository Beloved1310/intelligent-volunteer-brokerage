"""Vercel Function for GET /api/evaluation (decision 12).

Vercel serves each api/*.py file at its own path and calls its `handler` class. The class is
app.py's Handler, so validation, the body limit and the no-logging rule live in one place.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # the repo root: app.py, brokerage/, data/

from app import Handler  # noqa: E402


class handler(Handler):  # noqa: N801  (Vercel looks for this exact name)
    pass
