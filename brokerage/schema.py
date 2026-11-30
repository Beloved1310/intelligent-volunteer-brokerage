"""Data-file validation against the JSON Schemas in data/schemas/ (decision 12).

The schemas are standard JSON Schema (draft 2020-12), so an editor can check a file as it
is typed. The validator here is standard library only (decision 01) and implements just the
keywords the schemas use. A schema that uses any other keyword is refused when it is
loaded: an ignored keyword would be a check that silently passes.

    check(data, "case")                         raise SchemaError listing every problem
    check(record, "opportunities", "opportunity")   validate against #/$defs/opportunity
"""
from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMAS = Path(__file__).resolve().parent.parent / "data" / "schemas"

ANNOTATIONS = {"$schema", "$id", "$comment", "$defs", "title", "description", "examples"}
SUPPORTED = {"type", "enum", "properties", "required", "additionalProperties", "patternProperties",
             "propertyNames", "items", "minItems", "uniqueItems", "minimum", "exclusiveMinimum",
             "minLength", "pattern", "$ref"}
SUBSCHEMA_MAPS = ("properties", "patternProperties", "$defs")
SUBSCHEMAS = ("items", "propertyNames", "additionalProperties")

TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


class SchemaError(ValueError):
    """A data file does not match its schema. A ValueError, so callers that already turn
    bad input into a clear message (decision 11) handle it unchanged."""

    def __init__(self, source: str, problems: List[str]):
        self.source, self.problems = source, problems
        super().__init__(f"{source} does not match its schema:\n  - " + "\n  - ".join(problems))


def _check_keywords(schema: Any, where: str) -> None:
    if not isinstance(schema, dict):
        if isinstance(schema, bool):
            return
        raise ValueError(f"Schema at {where} must be an object or a boolean")
    unknown = set(schema) - SUPPORTED - ANNOTATIONS
    if unknown:
        raise ValueError(f"Schema at {where} uses unsupported keywords {sorted(unknown)}; "
                         f"supported: {sorted(SUPPORTED)}")
    for key in SUBSCHEMA_MAPS:
        for name, sub in schema.get(key, {}).items():
            _check_keywords(sub, f"{where}/{key}/{name}")
    for key in SUBSCHEMAS:
        if key in schema:
            _check_keywords(schema[key], f"{where}/{key}")


@lru_cache(maxsize=None)
def _load(name: str) -> str:
    path = SCHEMAS / f"{name}.schema.json"
    text = path.read_text(encoding="utf-8")
    _check_keywords(json.loads(text), name)
    return text


def load_schema(name: str) -> Dict[str, Any]:
    """The named schema from data/schemas/, keyword-checked once. A fresh dict every call."""
    return json.loads(_load(name))


def _at(path: str, key: Any) -> str:
    if isinstance(key, int):
        return f"{path}[{key}]"
    return f"{path}.{key}" if path else str(key)


def _resolve(root: Dict[str, Any], ref: str) -> Dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"Only local references are supported, not {ref!r}")
    node: Any = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _validate(value: Any, schema: Any, root: Dict[str, Any], path: str, out: List[str]) -> None:
    where = path or "(top level)"
    if schema is True:
        return
    if schema is False:
        out.append(f"{where}: is not allowed")
        return
    if "$ref" in schema:
        _validate(value, _resolve(root, schema["$ref"]), root, path, out)
    if "type" in schema:
        allowed = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(TYPES[t](value) for t in allowed):
            out.append(f"{where}: {value!r} should be {' or '.join(allowed)}")
            return
    if isinstance(value, float) and not math.isfinite(value):
        out.append(f"{where}: {value!r} is not a finite number")
        return
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{where}: {value!r} is not one of {schema['enum']}")
    if TYPES["number"](value):
        if "minimum" in schema and value < schema["minimum"]:
            out.append(f"{where}: {value!r} should be {schema['minimum']} or more")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            out.append(f"{where}: {value!r} should be above {schema['exclusiveMinimum']}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            out.append(f"{where}: should not be empty")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            out.append(f"{where}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            out.append(f"{where}: needs at least {schema['minItems']} item(s)")
        if schema.get("uniqueItems"):
            seen = [json.dumps(v, sort_keys=True) for v in value]
            if len(seen) != len(set(seen)):
                out.append(f"{where}: has repeated items")
        if "items" in schema:
            for i, item in enumerate(value):
                _validate(item, schema["items"], root, _at(path, i), out)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                out.append(f"{_at(path, key)}: is required")
        props, patterns = schema.get("properties", {}), schema.get("patternProperties", {})
        for key, item in value.items():
            if "propertyNames" in schema:
                _validate(key, schema["propertyNames"], root, _at(path, key) + " (name)", out)
            matched = False
            if key in props:
                matched = True
                _validate(item, props[key], root, _at(path, key), out)
            for pattern, sub in patterns.items():
                if re.search(pattern, key):
                    matched = True
                    _validate(item, sub, root, _at(path, key), out)
            if not matched and "additionalProperties" in schema:
                extra = schema["additionalProperties"]
                if extra is False:
                    choices = sorted(props)
                    out.append(f"{_at(path, key)}: unknown field. Expected one of {choices}")
                else:
                    _validate(item, extra, root, _at(path, key), out)


def problems(data: Any, name: str, definition: Optional[str] = None) -> List[str]:
    """Every way `data` fails the named schema (or one of its $defs); empty if it passes."""
    root = load_schema(name)
    schema = root["$defs"][definition] if definition else root
    out: List[str] = []
    _validate(data, schema, root, "", out)
    return out


def check(data: Any, name: str, definition: Optional[str] = None, source: Optional[str] = None) -> Any:
    """Return `data` unchanged if it matches the schema. Otherwise raise SchemaError."""
    found = problems(data, name, definition)
    if found:
        raise SchemaError(source or definition or name, found)
    return data
