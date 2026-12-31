#!/usr/bin/env python3
"""Validate the candidate-only 24-family overlay against the authoritative UEE matrix."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CROSSWALK_PATH = ROOT / "docs/IMIA_OMEGA_EVENTUALITY_FAMILY_CROSSWALK_V1.json"
MATRIX_PATH = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
EXPECTED_FAMILIES = tuple(f"FAM-{index:02d}" for index in range(1, 25))


def git_blob_sha(content: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(content)).encode() + b"\0" + content).hexdigest()


def validate(crosswalk: dict[str, Any], matrix: dict[str, Any], matrix_bytes: bytes) -> list[str]:
    errors: list[str] = []
    if crosswalk.get("schema_version") != "imia.omega.eventuality_family_crosswalk.v1":
        errors.append("unsupported family crosswalk schema")
    if crosswalk.get("family_count") != 24:
        errors.append("family_count must be 24")
    families = crosswalk.get("families")
    if not isinstance(families, list) or len(families) != 24:
        return errors + ["families must contain exactly 24 records"]

    expected_sha = crosswalk.get("sources", {}).get("operational_matrix_git_blob_sha")
    if expected_sha != git_blob_sha(matrix_bytes):
        errors.append("operational matrix source digest mismatch; reconcile the family crosswalk")

    domains = {item.get("id"): item for item in matrix.get("domains", []) if isinstance(item, dict)}
    scenarios = {item.get("id"): item for item in matrix.get("scenarios", []) if isinstance(item, dict)}
    if len(scenarios) != 140:
        errors.append("authoritative operational matrix must contain 140 scenarios")

    ids = [item.get("family_id") if isinstance(item, dict) else None for item in families]
    if tuple(ids) != EXPECTED_FAMILIES:
        errors.append("family IDs must be unique and ordered FAM-01 through FAM-24")

    for family in families:
        if not isinstance(family, dict):
            continue
        family_id = family.get("family_id", "<missing>")
        domain_refs = family.get("candidate_domain_refs")
        scenario_refs = family.get("candidate_scenario_refs")
        if not isinstance(domain_refs, list) or not domain_refs or len(domain_refs) != len(set(domain_refs)):
            errors.append(f"{family_id}: candidate domains must be a non-empty unique list")
            continue
        if any(domain_id not in domains for domain_id in domain_refs):
            errors.append(f"{family_id}: unknown candidate domain reference")
            continue
        if not isinstance(scenario_refs, list) or not scenario_refs or len(scenario_refs) != len(set(scenario_refs)):
            errors.append(f"{family_id}: candidate scenarios must be a non-empty unique list")
            continue
        expected_scenarios = [
            scenario_id for scenario_id, scenario in scenarios.items()
            if scenario.get("domain") in domain_refs
        ]
        if scenario_refs != expected_scenarios:
            errors.append(f"{family_id}: scenario references do not exactly match the cited source domains")
        if family.get("relation") != "CANDIDATE_DOMAIN_OVERLAY_ONLY":
            errors.append(f"{family_id}: relation must remain candidate-only")
        if family.get("canonical_event_links") != []:
            errors.append(f"{family_id}: canonical mappings require the existing human review process")
        if family.get("mapping_status") != "UNREVIEWED":
            errors.append(f"{family_id}: family mapping must remain UNREVIEWED")
        if family.get("coverage_status") != "NOT_ESTABLISHED":
            errors.append(f"{family_id}: catalog presence cannot claim implementation coverage")
        review = family.get("review", {})
        if review != {
            "status": "NOT_REVIEWED", "reviewer": None, "rationale": None,
            "evidence_refs": [], "reviewed_commit": None,
        }:
            errors.append(f"{family_id}: this candidate-only increment cannot carry review approval")
    return errors


def main() -> int:
    matrix_bytes = MATRIX_PATH.read_bytes()
    crosswalk = json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))
    matrix = json.loads(matrix_bytes)
    errors = validate(crosswalk, matrix, matrix_bytes)
    if errors:
        raise SystemExit("\n".join(errors))
    total_refs = sum(len(item["candidate_scenario_refs"]) for item in crosswalk["families"])
    print(f"PASS: {len(crosswalk['families'])} candidate families; {total_refs} candidate scenario references")
    print("PASS: source digest, family identity, domain links, and candidate-only governance")
    print("STATUS: semantic mappings and implementation coverage remain NOT_ESTABLISHED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
