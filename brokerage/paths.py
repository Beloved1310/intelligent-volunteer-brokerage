"""Where the data files live. One place, so no module imports another just to find data/."""
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
