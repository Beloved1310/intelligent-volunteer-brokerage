"""Cleaning and checking what a person types, before any rule reads it.

One place for the rules on free text, so the first request (Case A), a change (Case B) and anyone
calling the API directly are treated the same (decision 11). Each refusal is a sentence a person can act on.
Unfamiliar wording is not refused here: the interpreter lists it as not understood (decision 01).
"""
import unicodedata

MAX_STATEMENT_CHARS = 1000

EMPTY = "Write what the volunteer says first."
NOT_TEXT = "The statement must be text."
NO_WORDS = "Write what the volunteer says in words."


def too_long(length: int) -> str:
    return f"Keep the statement under {MAX_STATEMENT_CHARS} characters. This one has {length}."


def _visible(ch: str) -> str:
    """Invisible control and formatting characters become spaces. Line breaks are kept, because a
    new line can end a sentence."""
    if ch == "\n":
        return ch
    return " " if unicodedata.category(ch).startswith("C") else ch


def clean_statement(value) -> str:
    """The statement, trimmed, with invisible characters removed and runs of spaces collapsed.
    Raises ValueError with a readable message if there is nothing usable, or too much."""
    if not isinstance(value, str):
        raise ValueError(NOT_TEXT)
    text = unicodedata.normalize("NFC", value.replace("\r\n", "\n").replace("\r", "\n"))
    text = "".join(_visible(ch) for ch in text)
    lines = (" ".join(line.split()) for line in text.split("\n"))
    text = "\n".join(line for line in lines if line)
    if not text:
        raise ValueError(EMPTY)
    if not any(ch.isalpha() for ch in text):
        raise ValueError(NO_WORDS)
    if len(text) > MAX_STATEMENT_CHARS:
        raise ValueError(too_long(len(text)))
    return text
