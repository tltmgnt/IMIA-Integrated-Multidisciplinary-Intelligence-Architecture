#!/usr/bin/env python3
"""Validate the scoped IMIA eventuality registry without third-party dependencies."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/assurance/EVENTUALITY_REGISTRY.json"
SCHEMA = ROOT / "docs/assurance/EVENTUALITY_REGISTRY.schema.json"
REQUIRED = {
    "id", "category", "trigger", "expected_behavior", "detection",
    "response", "test", "status", "severity", "evidence",
}
STATUSES = {
    "NOT_IMPLEMENTED", "NOT_TESTED", "PASS", "FAIL", "BLOCKED",
    "NOT_APPLICABLE",
}
SEVERITIES = {"critical", "high", "medium", "low"}


def validate(registry: dict[str, object], schema: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("unsupported or missing JSON Schema dialect")
    if registry.get("schema_version") != "1.0.0":
        errors.append("unsupported registry schema_version")
    scope = registry.get("scope")
    if not isinstance(scope, dict) or not isinstance(scope.get("repository"), str):
        errors.append("scope.repository must be a string")
    if not isinstance(scope, dict) or not isinstance(scope.get("pull_request"), int):
        errors.append("scope.pull_request must be an integer")
    events = registry.get("events")
    if not isinstance(events, list) or not events:
        errors.append("events must be a non-empty array")
        return errors
    seen: set[str] = set()
    for index, event in enumerate(events):
        prefix = f"events[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = REQUIRED - event.keys()
        if missing:
            errors.append(f"{prefix} missing fields: {', '.join(sorted(missing))}")
        event_id = event.get("id")
        if not isinstance(event_id, str) or len(event_id) != 8 or not event_id.startswith("UARE-") or not event_id[5:].isdigit():
            errors.append(f"{prefix}.id must match UARE-NNN")
        elif event_id in seen:
            errors.append(f"duplicate event id: {event_id}")
        else:
            seen.add(event_id)
        if event.get("status") not in STATUSES:
            errors.append(f"{prefix}.status is not a supported disposition")
        if event.get("severity") not in SEVERITIES:
            errors.append(f"{prefix}.severity is not supported")
        if not isinstance(event.get("evidence"), list):
            errors.append(f"{prefix}.evidence must be an array")
        for field in ("category", "trigger", "expected_behavior", "detection", "response", "test"):
            if not isinstance(event.get(field), str) or not event[field].strip():
                errors.append(f"{prefix}.{field} must be a non-empty string")
    return errors


def main() -> int:
    try:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"registry validation input error: {exc}", file=sys.stderr)
        return 2
    errors = validate(registry, schema)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Validated {len(registry['events'])} eventualities.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
