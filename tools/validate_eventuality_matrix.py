#!/usr/bin/env python3
"""Validate UEE catalogue structure without promoting scenario status."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ALLOWED_DISPOSITIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE", "BLOCK"}
ALLOWED_SEVERITIES = {"S0", "S1", "S2", "S3", "S4"}
ALLOWED_STATUSES = {
    "SPECIFIED", "IMPLEMENTED", "TESTED", "INDEPENDENTLY_REPRODUCED", "ACCEPTED"
}
REQUIRED_FIELDS = {
    "id", "domain", "domain_label", "title", "trigger", "severity",
    "expected_disposition", "evidence_required", "acceptance_condition",
    "status", "evidence_refs",
}
REQUIRED_TEXT_FIELDS = ("id", "domain", "domain_label", "title", "trigger", "acceptance_condition")


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_matrix(matrix: Any) -> list[str]:
    """Return all detectable catalogue-integrity errors; malformed input never raises."""
    errors: list[str] = []
    if not isinstance(matrix, dict):
        return ["matrix must be an object"]
    if matrix.get("schema_version") != "imia.uee.eventuality_matrix.v1":
        errors.append("unsupported or missing schema_version")

    scenarios = matrix.get("scenarios")
    if not isinstance(scenarios, list):
        return errors + ["scenarios must be a list"]
    if not isinstance(matrix.get("scenario_count"), int) or isinstance(matrix.get("scenario_count"), bool):
        errors.append("scenario_count must be an integer")
    elif matrix["scenario_count"] != len(scenarios):
        errors.append("scenario_count does not match scenarios length")

    ids: set[str] = set()
    scenario_domains: dict[str, str] = {}
    for index, scenario in enumerate(scenarios):
        prefix = f"scenarios[{index}]"
        if not isinstance(scenario, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = REQUIRED_FIELDS - scenario.keys()
        if missing:
            errors.append(f"{prefix} missing fields: {', '.join(sorted(missing))}")
            continue

        for field in REQUIRED_TEXT_FIELDS:
            if not _nonempty_string(scenario[field]):
                errors.append(f"{prefix}.{field} must be a non-empty string")

        scenario_id = scenario["id"]
        domain_id = scenario["domain"]
        if _nonempty_string(scenario_id):
            if scenario_id in ids:
                errors.append(f"duplicate scenario id: {scenario_id}")
            else:
                ids.add(scenario_id)
                if _nonempty_string(domain_id):
                    scenario_domains[scenario_id] = domain_id

        if not isinstance(scenario["severity"], str) or scenario["severity"] not in ALLOWED_SEVERITIES:
            errors.append(f"{prefix}.severity is invalid")
        if (
            not isinstance(scenario["expected_disposition"], str)
            or scenario["expected_disposition"] not in ALLOWED_DISPOSITIONS
        ):
            errors.append(f"{prefix}.expected_disposition is invalid")
        if not isinstance(scenario["status"], str) or scenario["status"] not in ALLOWED_STATUSES:
            errors.append(f"{prefix}.status is invalid")

        required = scenario["evidence_required"]
        if (
            not isinstance(required, list)
            or not required
            or any(not _nonempty_string(item) for item in required)
        ):
            errors.append(f"{prefix}.evidence_required must be a non-empty list of strings")

        refs = scenario["evidence_refs"]
        if not isinstance(refs, list) or any(not _nonempty_string(item) for item in refs):
            errors.append(f"{prefix}.evidence_refs must be a list of non-empty strings")
        elif scenario["status"] != "SPECIFIED" and not refs:
            errors.append(f"{prefix} cannot advance status without evidence_refs")

    domains = matrix.get("domains")
    if not isinstance(domains, list):
        return errors + ["domains must be a list"]

    domain_ids: set[str] = set()
    indexed_ids: list[str] = []
    domain_labels: dict[str, str] = {}
    for index, domain in enumerate(domains):
        prefix = f"domains[{index}]"
        if not isinstance(domain, dict):
            errors.append(f"{prefix} must be an object")
            continue
        domain_id = domain.get("id")
        label = domain.get("label")
        scenario_ids = domain.get("scenario_ids")
        if not _nonempty_string(domain_id):
            errors.append(f"{prefix}.id must be a non-empty string")
            continue
        if domain_id in domain_ids:
            errors.append(f"duplicate domain id: {domain_id}")
        domain_ids.add(domain_id)
        if not _nonempty_string(label):
            errors.append(f"{prefix}.label must be a non-empty string")
        else:
            domain_labels[domain_id] = label
        if not isinstance(scenario_ids, list) or any(
            not _nonempty_string(item) for item in scenario_ids
        ):
            errors.append(f"{prefix}.scenario_ids must be a list of non-empty strings")
            continue
        if len(scenario_ids) != len(set(scenario_ids)):
            errors.append(f"{prefix}.scenario_ids contains duplicate IDs")
        indexed_ids.extend(scenario_ids)
        for scenario_id in scenario_ids:
            if scenario_domains.get(scenario_id) != domain_id:
                errors.append(
                    f"{prefix} indexes {scenario_id!r} under the wrong or unknown domain"
                )

    if len(indexed_ids) != len(set(indexed_ids)):
        errors.append("domain scenario_ids must index each scenario exactly once")
    if set(indexed_ids) != ids:
        errors.append("domain scenario_ids must cover each scenario exactly by ID")
    for scenario_id, domain_id in scenario_domains.items():
        if domain_id not in domain_ids:
            errors.append(f"scenario {scenario_id} references unknown domain {domain_id}")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        "docs/UEE_EVENTUALITY_MATRIX_V1.json"
    )
    try:
        matrix = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"matrix load failed: {exc}", file=sys.stderr)
        return 2
    errors = validate_matrix(matrix)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print(f"VALID: {len(matrix['scenarios'])} scenarios; catalogue only, no scenario promoted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
