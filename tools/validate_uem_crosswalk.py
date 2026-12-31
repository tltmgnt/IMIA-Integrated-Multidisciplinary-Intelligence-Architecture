#!/usr/bin/env python3
"""Validate the UEM crosswalk against canonical source inventories.

Mappings are suggestions until explicitly reviewed. This tool does not infer
semantic equivalence and never promotes implementation or coverage status.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "docs/assurance/UEM_100_DOMAIN_CROSSWALK.json"
TAXONOMY_PATH = ROOT / "docs/assurance/UEM_100_DOMAIN_TAXONOMY.json"
MATRIX_PATH = ROOT / "docs/UEE_EVENTUALITY_MATRIX_V1.json"
CATALOG_PATH = ROOT / "research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json"
KINDS = {"operational_scenario", "canonical_event"}
RELATIONSHIPS = {"direct", "supporting", "overlap"}
STATUSES = {"PROPOSED", "APPROVED", "REJECTED"}


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_mapping(mapping: Any, prefix: str, scenario_ids: set[str],
                   event_ids: set[str]) -> list[str]:
    errors: list[str] = []
    if not isinstance(mapping, dict):
        return [f"{prefix} must be an object"]
    for field in ("mapping_id", "target_id", "rationale"):
        if not _nonempty(mapping.get(field)):
            errors.append(f"{prefix}.{field} must be a non-empty string")
    kind = mapping.get("target_kind")
    if not isinstance(kind, str) or kind not in KINDS:
        errors.append(f"{prefix}.target_kind is invalid")
    elif _nonempty(mapping.get("target_id")):
        valid_ids = scenario_ids if kind == "operational_scenario" else event_ids
        if mapping["target_id"] not in valid_ids:
            errors.append(f"{prefix}.target_id does not exist in its declared source inventory")
    if not isinstance(mapping.get("relationship"), str) or mapping["relationship"] not in RELATIONSHIPS:
        errors.append(f"{prefix}.relationship is invalid")
    status = mapping.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        errors.append(f"{prefix}.status is invalid")
    refs = mapping.get("evidence_refs")
    if not isinstance(refs, list) or any(not _nonempty(ref) for ref in refs):
        errors.append(f"{prefix}.evidence_refs must be a list of non-empty strings")
    reviewer = mapping.get("reviewed_by")
    reviewed_at = mapping.get("reviewed_at")
    if status == "APPROVED":
        if not _nonempty(reviewer):
            errors.append(f"{prefix} APPROVED mapping requires reviewed_by")
        if not _nonempty(reviewed_at):
            errors.append(f"{prefix} APPROVED mapping requires reviewed_at")
        if not isinstance(refs, list) or not refs:
            errors.append(f"{prefix} APPROVED mapping requires evidence_refs")
    if status == "REJECTED" and (not _nonempty(reviewer) or not _nonempty(reviewed_at)):
        errors.append(f"{prefix} REJECTED mapping requires reviewer and review timestamp")
    if reviewer is not None and not _nonempty(reviewer):
        errors.append(f"{prefix}.reviewed_by must be null or non-empty")
    if reviewed_at is not None and not _nonempty(reviewed_at):
        errors.append(f"{prefix}.reviewed_at must be null or non-empty")
    if isinstance(reviewed_at, str):
        try:
            from datetime import datetime
            datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"{prefix}.reviewed_at must be ISO-8601")
    return errors


def validate_crosswalk(value: Any, taxonomy: Any, matrix: Any, catalog: Any) -> list[str]:
    """Validate identities, source references and human approval gates."""
    if not isinstance(value, dict):
        return ["crosswalk must be an object"]
    errors: list[str] = []
    if value.get("schema_version") != "imia.omega.uem_crosswalk.v1":
        errors.append("unsupported schema_version")
    if value.get("authority") != "REVIEW_GATED_CROSSWALK":
        errors.append("crosswalk authority is invalid")
    policy = value.get("mapping_policy")
    expected_policy = {
        "no_inference": True,
        "label_similarity_is_not_equivalence": True,
        "approval_requires_human_reviewer": True,
        "approval_requires_evidence_refs": True,
        "mapping_does_not_imply_implementation_or_coverage": True,
    }
    if policy != expected_policy:
        errors.append("mapping_policy must preserve all fail-closed rules")
    if not isinstance(taxonomy, dict) or not isinstance(taxonomy.get("domains"), list):
        return errors + ["taxonomy source is malformed"]
    if not isinstance(matrix, dict) or not isinstance(matrix.get("scenarios"), list):
        return errors + ["operational scenario source is malformed"]
    if not isinstance(catalog, dict) or not isinstance(catalog.get("events"), list):
        return errors + ["canonical event source is malformed"]

    taxonomy_ids = [d.get("id") for d in taxonomy["domains"] if isinstance(d, dict)]
    scenario_ids = {s.get("id") for s in matrix["scenarios"] if isinstance(s, dict)}
    event_ids = {e.get("event_id") for e in catalog["events"] if isinstance(e, dict)}
    if len(taxonomy_ids) != 100 or len(set(taxonomy_ids)) != 100:
        errors.append("taxonomy source must contain 100 unique domain IDs")
    domains = value.get("domains")
    if not isinstance(domains, list):
        return errors + ["domains must be a list"]
    if len(domains) != len(taxonomy_ids):
        errors.append("crosswalk must contain one row per taxonomy domain")
    seen_domain_ids: set[str] = set()
    mapping_ids: set[str] = set()
    mapped_count = 0
    for index, row in enumerate(domains):
        prefix = f"domains[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        domain_id = row.get("taxonomy_domain_id")
        if not _nonempty(domain_id):
            errors.append(f"{prefix}.taxonomy_domain_id must be non-empty")
        elif domain_id in seen_domain_ids:
            errors.append(f"{prefix} duplicates taxonomy domain {domain_id}")
        else:
            seen_domain_ids.add(domain_id)
        if index < len(taxonomy_ids) and domain_id != taxonomy_ids[index]:
            errors.append(f"{prefix} must preserve taxonomy order and identity")
        mappings = row.get("mappings")
        if not isinstance(mappings, list):
            errors.append(f"{prefix}.mappings must be a list")
            continue
        approved = 0
        local_targets: set[tuple[str, str]] = set()
        for j, mapping in enumerate(mappings):
            mprefix = f"{prefix}.mappings[{j}]"
            errors.extend(_valid_mapping(mapping, mprefix, scenario_ids, event_ids))
            if not isinstance(mapping, dict):
                continue
            mid = mapping.get("mapping_id")
            if _nonempty(mid):
                if mid in mapping_ids:
                    errors.append(f"{mprefix}.mapping_id must be globally unique")
                mapping_ids.add(mid)
            target_kind = mapping.get("target_kind")
            target_id = mapping.get("target_id")
            if isinstance(target_kind, str) and isinstance(target_id, str):
                target = (target_kind, target_id)
                if target in local_targets:
                    errors.append(f"{mprefix} duplicates a target within its domain")
                local_targets.add(target)
            if mapping.get("status") == "APPROVED":
                approved += 1
        expected_status = "UNMAPPED" if not mappings else (
            "MAPPED" if approved == len(mappings) and approved else
            "PARTIALLY_MAPPED" if approved else "PROPOSED"
        )
        if row.get("mapping_status") != expected_status:
            errors.append(f"{prefix}.mapping_status must be {expected_status}")
        if approved:
            mapped_count += 1
    if seen_domain_ids != set(taxonomy_ids):
        errors.append("crosswalk must cover every taxonomy domain exactly once")
    if type(value.get("domain_count")) is not int or value["domain_count"] != len(taxonomy_ids):
        errors.append("domain_count must equal taxonomy domain count")
    if type(value.get("mapped_domain_count")) is not int or value["mapped_domain_count"] != mapped_count:
        errors.append("mapped_domain_count must equal domains with approved mappings")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
        matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"crosswalk or source inventory load failed: {exc}", file=sys.stderr)
        return 2
    errors = validate_crosswalk(value, taxonomy, matrix, catalog)
    if errors:
        print(chr(10).join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print(f"VALID: {len(value['domains'])} domains; {value['mapped_domain_count']} with approved mappings; no coverage promoted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
