#!/usr/bin/env python3
"""Validate the Ω∞ candidate overlay without promoting canonical coverage."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "research/p-vs-np/eventuality/OMEGA_EVENTUALITY_CANDIDATES.json"
DISPOSITIONS = {"ACCEPT", "REJECT", "REVALIDATE", "ESCALATE", "BLOCK"}
IMPLEMENTATION = {"NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED", "IMPLEMENTED"}
EXECUTION = {"NOT_RUN", "PASS", "FAIL", "INCONCLUSIVE", "BLOCKED"}


def validate(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["catalog root must be an object"]
    if data.get("schema_version") != "imia.omega.eventuality_candidates.v1":
        errors.append("unsupported schema_version")
    policy = data.get("policy")
    required = ("canonical_taxonomy_is_authoritative",
                "unmapped_candidates_never_count_as_canonical_coverage",
                "unknown_never_pass", "specification_is_not_execution",
                "classification_requires_review", "acceptance_requires_exact_head_evidence")
    if not isinstance(policy, dict) or any(policy.get(key) is not True for key in required):
        errors.append("required fail-closed policy flags must all be true")
    scenarios, domains = data.get("scenarios"), data.get("domains")
    if not isinstance(scenarios, list):
        return errors + ["scenarios must be an array"]
    if not isinstance(domains, list):
        return errors + ["domains must be an array"]
    if data.get("scenario_count") != 200 or len(scenarios) != 200:
        errors.append("scenario_count and inventory must equal 200")
    if data.get("domain_count") != 20 or len(domains) != 20:
        errors.append("domain_count and inventory must equal 20")
    ids: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(scenarios):
        if not isinstance(row, dict):
            errors.append(f"scenarios[{index}] must be an object")
            continue
        sid = row.get("id")
        if not isinstance(sid, str) or len(sid) != 5 or not sid.startswith("EV"):
            errors.append(f"scenarios[{index}].id must be EV plus three digits")
            continue
        ids.append(sid)
        by_id[sid] = row
        for field in ("event_scope_id", "domain", "domain_label", "title", "trigger", "required_response"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                errors.append(f"{sid}: {field} must be non-empty text")
        if row.get("canonical_event_id") != "UNCLASSIFIED" or row.get("classification_status") != "UNCLASSIFIED":
            errors.append(f"{sid}: candidate cannot claim canonical classification")
        if row.get("investigation_required") is not True:
            errors.append(f"{sid}: unclassified candidate must require investigation")
        if row.get("implementation_status") not in IMPLEMENTATION:
            errors.append(f"{sid}: invalid implementation_status")
        if row.get("execution_status") not in EXECUTION:
            errors.append(f"{sid}: invalid execution_status")
        if row.get("expected_tect_x") not in DISPOSITIONS:
            errors.append(f"{sid}: invalid expected_tect_x")
        if row.get("execution_status") == "PASS":
            errors.append(f"{sid}: candidate overlay cannot establish canonical coverage PASS")
        if row.get("test_refs") != [] or row.get("evidence_refs") != []:
            errors.append(f"{sid}: test/evidence refs cannot be fabricated")
    expected = [f"EV{i:03d}" for i in range(1, 201)]
    if ids != expected:
        errors.append("candidate IDs must be unique, ordered, and exactly EV001-EV200")
    domain_ids: set[str] = set()
    indexed: list[str] = []
    for index, domain in enumerate(domains):
        if not isinstance(domain, dict):
            errors.append(f"domains[{index}] must be an object")
            continue
        did, label, members = domain.get("id"), domain.get("label"), domain.get("scenario_ids")
        if not isinstance(did, str) or not did or did in domain_ids:
            errors.append(f"domains[{index}] has invalid or duplicate id")
            continue
        domain_ids.add(did)
        if not isinstance(label, str) or not label.strip() or not isinstance(members, list):
            errors.append(f"domains[{index}] requires label and scenario_ids")
            continue
        if len(members) != 10:
            errors.append(f"{did}: each domain must index exactly 10 candidates")
        indexed.extend(members)
        for sid in members:
            row = by_id.get(sid)
            if row is None or row.get("domain") != did or row.get("domain_label") != label:
                errors.append(f"{did}: invalid or mismatched scenario reference {sid!r}")
    if len(indexed) != len(set(indexed)) or set(indexed) != set(expected):
        errors.append("domain index must cover every candidate exactly once")
    return errors


def main() -> int:
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot load candidate catalog: {exc}", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors), file=sys.stderr)
        return 1
    print("VALID: 200 candidate eventualities across 20 domains; all UNCLASSIFIED and NOT_RUN.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
