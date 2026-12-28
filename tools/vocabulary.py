"""Construct JSON Schema for a model's one-expression reply."""

from __future__ import annotations

import re

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"expr": {"type": "string"}},
    "required": ["expr"],
    "additionalProperties": False,
}


def short_name(qualified):
    return ".".join(qualified.split(".")[-2:])


def schema(functions, variables):
    """Constrain vocabulary. Parsing, type checking, and testing are still required."""
    names = sorted({short_name(fn) for fn in functions})
    args = sorted(set(variables))
    if not names or any(not re.fullmatch(r"[A-Z][A-Za-z0-9]*\.[a-z_][a-z0-9_]*", n) for n in names):
        raise ValueError("Expected a list of qualified Emela function names")
    if any(not re.fullmatch(r"[a-z][a-z0-9_]*", v) for v in args):
        raise ValueError("--vars expects comma-separated Emela parameter names")
    word = "(" + "|".join(re.escape(v) for v in [*names, *args]) + ")"
    pattern = f"^{word}([(), ]+{word})*[() ]*$"
    return {**ANSWER_SCHEMA, "properties": {"expr": {"type": "string", "pattern": pattern}}}
