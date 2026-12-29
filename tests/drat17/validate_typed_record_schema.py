#!/usr/bin/env python3
"""Validate the R25-16 JSON Schema and positive/negative typed-record fixtures."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "research/p-vs-np/R25_16_TYPED_RECORD_WIRE_SCHEMA.json"
schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)

valid = [
    {"kind": "Add", "clause": [1, -2], "line": 2},
    {"kind": "Delete", "clause": [2], "line": 3},
    {"kind": "Add", "clause": [], "line": 4},
]
validator.validate(valid)

# The Rust decoder parses i64 and explicitly rejects i64::MIN because its
# absolute value cannot be represented as a positive i64 literal.
validator.validate([
    {"kind": "Add", "clause": [-9223372036854775807, 9223372036854775807], "line": 1}
])

invalid = [
    [{"kind": "Add", "clause": [0], "line": 1}],
    [{"kind": "Replace", "clause": [1], "line": 1}],
    [{"kind": "Add", "clause": [1]}],
    [{"kind": "Delete", "clause": [1], "line": 0}],
    [{"kind": "Add", "clause": [1], "line": 1, "extra": True}],
    [{"kind": "Add", "clause": ["1"], "line": 1}],
    [{"kind": "Add", "clause": [-9223372036854775808], "line": 1}],
    [{"kind": "Add", "clause": [9223372036854775808], "line": 1}],
]
for index, instance in enumerate(invalid, start=1):
    try:
        validator.validate(instance)
    except ValidationError:
        continue
    raise SystemExit(f"negative schema fixture {index} was incorrectly accepted")

print("R25-16 typed-record JSON Schema: valid fixtures accepted; 8 invalid fixtures rejected")
