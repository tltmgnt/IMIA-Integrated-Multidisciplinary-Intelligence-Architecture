#!/usr/bin/env python3
"""Reconcile scoped eventuality inventories without silently assigning canonical IDs.

The tool reports explicit mappings, unmapped local events, duplicate local IDs,
exact-text duplicate candidates, and six-dimension coverage. Similarity is
diagnostic only: no candidate is promoted to a canonical mapping.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_PATH = Path("research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json")
REGISTRY_PATH = Path("research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json")
DIMENSIONS = ("detection", "classification", "handling", "evidence", "recovery", "governance")
LOCAL_CATALOGS = {
    "pr-repair-runtime": Path("docs/PR_REPAIR_RUNTIME_EVENTUALITY_CATALOG.json"),
    "alr-durable-scheduler": Path("schemas/alr_durable_scheduler_eventualities.json"),
    "gtp-parallel-engine": Path("docs/GTP_PARALLEL_ENGINE_EVENTUALITY_CATALOG.json"),
    "gtp-01-theorem-contract": Path("research/general-theorem/EVENTUALITY_CATALOG.json"),
}
CANONICAL_ID = re.compile(r"^E(?:00[1-9]|0[1-9][0-9]|1[0-5][0-9]|160)$")
PASS_STATES = {"PASS", "VERIFIED", "ACCEPTED"}
UNKNOWN_STATES = {"", "UNKNOWN", "NOT_ASSESSED", "NOT_TESTED", "NOT_IMPLEMENTED", "UNCLASSIFIED", None}


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: catalog root must be an object")
    events = value.get("events")
    if not isinstance(events, list):
        raise ValueError(f"{path}: 'events' must be an array")
    return value


def _event_id(event: dict[str, Any]) -> str:
    for key in ("event_id", "event_scope_id", "id"):
        value = event.get(key)
        if isinstance(value, str) and value:
            return value
    raise ValueError("event has no non-empty event_id, event_scope_id, or id")


def _label(event: dict[str, Any]) -> str:
    for key in ("eventuality", "trigger", "name", "event_type", "title", "description"):
        value = event.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _normalize(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


def _coverage(event: dict[str, Any]) -> dict[str, str]:
    raw = event.get("coverage")
    if not isinstance(raw, dict):
        raw = {}
    aliases = {"evidence_persistence": "evidence", "persistence": "evidence"}
    result = {}
    for dimension in DIMENSIONS:
        value = raw.get(dimension)
        if value is None and dimension == "evidence":
            value = raw.get("evidence_persistence")
        result[dimension] = str(value).upper() if value is not None else "UNKNOWN"
    return result


def reconcile(root: Path = ROOT) -> dict[str, Any]:
    canonical = _load(root / CANONICAL_PATH)
    registry = _load(root / REGISTRY_PATH)
    canonical_events = canonical["events"]
    canonical_ids = [_event_id(event) for event in canonical_events]
    expected_ids = [f"E{number:03d}" for number in range(1, 161)]
    if canonical_ids != expected_ids:
        raise ValueError("canonical catalog must contain ordered unique IDs E001..E160")
    if len({_event_id(event) for event in registry["events"]}) != 160:
        raise ValueError("universal registry must contain 160 unique event IDs")
    registry_by_id = {_event_id(event): event for event in registry["events"]}
    if set(registry_by_id) != set(canonical_ids):
        raise ValueError("universal registry IDs do not match canonical catalog")

    local_events: list[dict[str, Any]] = []
    duplicate_ids: list[dict[str, str]] = []
    for scope, relative_path in LOCAL_CATALOGS.items():
        path = root / relative_path
        if not path.is_file():
            continue
        catalog = _load(path)
        seen: set[str] = set()
        for event in catalog["events"]:
            if not isinstance(event, dict):
                raise ValueError(f"{path}: every event must be an object")
            identifier = _event_id(event)
            if identifier in seen:
                duplicate_ids.append({"scope": scope, "event_id": identifier})
            seen.add(identifier)
            local_events.append({
                "scope": scope,
                "catalog_path": relative_path.as_posix(),
                "event_id": identifier,
                "label": _label(event),
                "normalized_label": _normalize(_label(event)),
                "explicit_canonical_id": event.get("canonical_event_id"),
                "classification_status": str(event.get("classification_status", "")).upper(),
                "mapping_status": str(event.get("mapping_status", "")).upper(),
                "investigation_required": event.get("investigation_required"),
                "coverage": _coverage(event),
            })

    mapped = []
    unmapped = []
    invalid_mappings = []
    for item in local_events:
        target = item["explicit_canonical_id"]
        approved = (
            item["classification_status"] in {"APPROVED", "CANONICAL_APPROVED"}
            or item["mapping_status"] in {"APPROVED", "CANONICAL_APPROVED"}
        )
        if target in canonical_ids and approved:
            mapped.append({**item, "canonical_event_id": target})
        elif target in (None, "", "UNCLASSIFIED"):
            unmapped.append(item)
        else:
            invalid_mappings.append({
                "scope": item["scope"], "event_id": item["event_id"],
                "claimed_canonical_event_id": target,
                "reason": "mapping is not an approved canonical ID assignment",
            })
            unmapped.append(item)

    # Exact normalized labels are useful duplicate candidates, never authoritative mappings.
    labels: dict[str, list[dict[str, str]]] = defaultdict(list)
    for item in local_events:
        if item["normalized_label"]:
            labels[item["normalized_label"]].append({
                "scope": item["scope"], "event_id": item["event_id"], "label": item["label"]
            })
    duplicate_candidates = [
        {"normalized_label": key, "occurrences": occurrences}
        for key, occurrences in sorted(labels.items()) if len(occurrences) > 1
    ]

    coverage_counts = {
        dimension: dict(sorted(Counter(item["coverage"][dimension] for item in local_events).items()))
        for dimension in DIMENSIONS
    }
    canonical_coverage = {
        dimension: dict(sorted(Counter(
            str(event.get("coverage", {}).get(dimension, "UNKNOWN")).upper()
            for event in registry["events"]
        ).items()))
        for dimension in DIMENSIONS
    }
    source_bytes = [(str(path), (root / path).read_bytes()) for path in
                    (CANONICAL_PATH, REGISTRY_PATH, *LOCAL_CATALOGS.values())
                    if (root / path).is_file()]
    digest = hashlib.sha256()
    for name, content in sorted(source_bytes):
        digest.update(name.encode("utf-8") + b"\0" + content + b"\0")

    return {
        "schema": "imia.eventuality-reconciliation.v1",
        "inventory_scope": "identified catalogs only; not an exhaustive universe of future events",
        "source_digest_sha256": digest.hexdigest(),
        "canonical": {
            "event_count": len(canonical_events),
            "registry_event_count": len(registry["events"]),
            "ids_valid": True,
        },
        "local": {
            "event_count": len(local_events),
            "by_scope": dict(sorted(Counter(item["scope"] for item in local_events).items())),
            "approved_canonical_mappings": len(mapped),
            "unmapped_events": len(unmapped),
            "invalid_or_unapproved_mappings": invalid_mappings,
            "duplicate_local_ids": duplicate_ids,
            "exact_label_duplicate_candidates": duplicate_candidates,
            "coverage": coverage_counts,
        },
        "canonical_registry_coverage": canonical_coverage,
        "events": local_events,
        "unmapped_event_refs": [
            {"scope": item["scope"], "event_id": item["event_id"]} for item in unmapped
        ],
        "assurance_boundary": (
            "Catalog reconciliation validates inventory identity and mapping metadata only. "
            "It does not establish event-handler correctness, runtime coverage, proof validity, "
            "independent reproduction, TECT-X acceptance, or physical-laboratory safety."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    parser.add_argument("--output", type=Path, help="write report JSON to this path")
    args = parser.parse_args()
    try:
        report = reconcile(args.root.resolve())
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"eventuality reconciliation FAILED: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
