"""Controlled export/import for append-only scientific memory.

Bundles preserve record order and lineage. A digest detects accidental or
unauthorized byte changes relative to the bundle; it is not a signature,
source-authentication mechanism, or proof of scientific truth.
"""
from __future__ import annotations

import hashlib
from copy import deepcopy
from typing import Any, Mapping

from imia.research_event_store import ResearchEventStore, canonical_json
from imia.scientific_memory import ScientificMemory, ScientificMemoryRecord

BUNDLE_SCHEMA = "imia.scientific-memory-export.v1"
BUNDLE_FIELDS = {
    "schema", "session_id", "record_count", "records",
    "records_sha256", "source_head_digest",
}


def _records_digest(records: list[dict[str, Any]]) -> str:
    return hashlib.sha256(canonical_json(records).encode("utf-8")).hexdigest()


def export_memory(memory: ScientificMemory) -> dict[str, Any]:
    """Create a deterministic, integrity-checkable export of one verified session."""
    if not isinstance(memory, ScientificMemory):
        raise TypeError("memory must be ScientificMemory")
    records = memory.records()
    verification = memory.verify()
    return {
        "schema": BUNDLE_SCHEMA,
        "session_id": memory.session_id,
        "record_count": len(records),
        "records": deepcopy(records),
        "records_sha256": _records_digest(records),
        "source_head_digest": verification["storage_integrity"]["head_digest"],
    }


def validate_bundle(bundle: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Validate bundle shape, digest, record schemas and append-order lineage."""
    if not isinstance(bundle, Mapping) or set(bundle) != BUNDLE_FIELDS:
        raise ValueError("bundle fields do not match the controlled export schema")
    if bundle.get("schema") != BUNDLE_SCHEMA:
        raise ValueError("unsupported scientific-memory export schema")
    session_id = bundle.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("bundle session_id is required")
    records = bundle.get("records")
    if not isinstance(records, list):
        raise ValueError("bundle records must be a list")
    count = bundle.get("record_count")
    if isinstance(count, bool) or not isinstance(count, int) or count != len(records):
        raise ValueError("bundle record_count does not match records")
    digest = bundle.get("records_sha256")
    if not isinstance(digest, str) or digest != _records_digest(records):
        raise ValueError("bundle records digest mismatch")
    head = bundle.get("source_head_digest")
    if (
        not isinstance(head, str)
        or len(head) != 64
        or any(character not in "0123456789abcdef" for character in head)
    ):
        raise ValueError("bundle source_head_digest is invalid")

    known_ids: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for position, item in enumerate(records):
        if not isinstance(item, Mapping) or item.get("schema") != "imia.scientific-memory-record.v1":
            raise ValueError(f"unsupported record schema at position {position}")
        expected_record_fields = {
            "schema", "record_id", "record_type", "content", "evidence_refs",
            "parent_record_ids", "supersedes_record_id", "metadata",
        }
        if set(item) != expected_record_fields:
            raise ValueError(f"record fields do not match schema at position {position}")
        evidence_refs = item.get("evidence_refs")
        parent_record_ids = item.get("parent_record_ids")
        if not isinstance(evidence_refs, list) or not isinstance(parent_record_ids, list):
            raise ValueError(f"record references must be arrays at position {position}")
        record = ScientificMemoryRecord(
            record_id=item.get("record_id"),
            record_type=item.get("record_type"),
            content=item.get("content"),
            evidence_refs=tuple(evidence_refs),
            parent_record_ids=tuple(parent_record_ids),
            supersedes_record_id=item.get("supersedes_record_id"),
            metadata=item.get("metadata", {}),
        )
        errors = record.validate()
        if errors:
            raise ValueError(f"invalid record at position {position}: {'; '.join(errors)}")
        if record.record_id in known_ids:
            raise ValueError(f"duplicate record_id in bundle: {record.record_id}")
        missing = set(record.parent_record_ids) - known_ids
        if missing:
            raise ValueError(f"bundle has forward or missing parent references: {sorted(missing)}")
        if record.supersedes_record_id is not None and record.supersedes_record_id not in known_ids:
            raise ValueError("bundle has forward or missing supersession reference")
        known_ids.add(record.record_id)
        normalized.append({
            "schema": "imia.scientific-memory-record.v1",
            "record_id": record.record_id,
            "record_type": record.record_type,
            "content": dict(record.content),
            "evidence_refs": list(record.evidence_refs),
            "parent_record_ids": list(record.parent_record_ids),
            "supersedes_record_id": record.supersedes_record_id,
            "metadata": dict(record.metadata or {}),
        })
    return normalized


def import_memory(
    store: ResearchEventStore,
    bundle: Mapping[str, Any],
    *,
    target_session_id: str,
) -> dict[str, Any]:
    """Import a validated bundle into an empty target session, preserving order.

    The target must be empty. Import is append-only; it never overwrites or merges
    existing records. For operational recovery, import into a disposable fresh
    database and switch it into service only after verify() succeeds.
    """
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be ResearchEventStore")
    if not isinstance(target_session_id, str) or not target_session_id.strip():
        raise ValueError("target_session_id is required")
    records = validate_bundle(bundle)
    if store.read_events(target_session_id):
        raise ValueError("target session must be empty")
    memory = ScientificMemory(store, target_session_id)
    for item in records:
        memory.append(ScientificMemoryRecord(
            record_id=item["record_id"],
            record_type=item["record_type"],
            content=item["content"],
            evidence_refs=tuple(item["evidence_refs"]),
            parent_record_ids=tuple(item["parent_record_ids"]),
            supersedes_record_id=item["supersedes_record_id"],
            metadata=item["metadata"],
        ))
    result = memory.verify()
    if result["record_count"] != len(records):
        raise RuntimeError("import verification record count mismatch")
    return {
        "schema": "imia.scientific-memory-import-result.v1",
        "source_session_id": bundle["session_id"],
        "target_session_id": target_session_id,
        "record_count": result["record_count"],
        "target_head_digest": result["storage_integrity"]["head_digest"],
        "storage_valid": result["storage_integrity"]["valid"],
        "scientific_truth_established": False,
        "source_authenticity_established": False,
    }
