"""Append-only scientific memory built on the ResearchOS event store.

Records preserve hypotheses, experiments, outcomes, decisions and theory revisions.
The memory layer does not infer truth, authenticate external evidence, or promote claims.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Mapping

from imia.research_event_store import ResearchEventStore, event_digest

SCHEMA = "imia.scientific-memory-record.v1"
EVENT_TYPE = "SCIENTIFIC_MEMORY_RECORD"


@dataclass(frozen=True)
class ScientificMemoryRecord:
    record_id: str
    record_type: str
    content: Mapping[str, Any]
    evidence_refs: tuple[str, ...] = ()
    parent_record_ids: tuple[str, ...] = ()
    supersedes_record_id: str | None = None
    metadata: Mapping[str, Any] | None = None

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.record_id, str) or not self.record_id.strip():
            errors.append("record_id must be a non-empty string")
        if not isinstance(self.record_type, str) or self.record_type not in {
            "DISCOVERY", "HYPOTHESIS", "EXPERIMENT", "OUTCOME",
            "DECISION", "THEORY_REVISION", "COUNTEREXAMPLE",
        }:
            errors.append("unsupported record_type")
        if not isinstance(self.content, Mapping):
            errors.append("content must be a mapping")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.evidence_refs
        ):
            errors.append("evidence_refs must be a tuple of non-empty strings")
        if not isinstance(self.parent_record_ids, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.parent_record_ids
        ):
            errors.append("parent_record_ids must be a tuple of non-empty strings")
        if len(set(self.parent_record_ids)) != len(self.parent_record_ids):
            errors.append("parent_record_ids must be unique")
        if self.record_id in self.parent_record_ids:
            errors.append("record cannot be its own parent")
        if self.supersedes_record_id is not None and (
            not isinstance(self.supersedes_record_id, str)
            or not self.supersedes_record_id.strip()
            or self.supersedes_record_id == self.record_id
        ):
            errors.append("supersedes_record_id must be a different non-empty ID")
        if self.metadata is not None and not isinstance(self.metadata, Mapping):
            errors.append("metadata must be a mapping")
        return errors


@dataclass(frozen=True)
class ScientificMemoryIndex:
    """Verified, immutable-in-order index snapshot for exact-field retrieval."""

    session_id: str
    head_digest: str
    records: tuple[dict[str, Any], ...]
    by_record_type: Mapping[str, tuple[int, ...]]
    by_evidence_ref: Mapping[str, tuple[int, ...]]
    by_parent_record_id: Mapping[str, tuple[int, ...]]
    by_superseded_record_id: Mapping[str, tuple[int, ...]]


class ScientificMemory:
    """Domain layer over ResearchEventStore; append-only and hash-chain verified."""

    def __init__(self, store: ResearchEventStore, session_id: str) -> None:
        if not isinstance(store, ResearchEventStore):
            raise TypeError("store must be a ResearchEventStore")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        self.store = store
        self.session_id = session_id

    def records(self) -> list[dict[str, Any]]:
        """Return the verified record history in append order."""
        events = self.store.read_events(self.session_id)
        result = []
        for event in events:
            if event["event_type"] == EVENT_TYPE:
                payload = event["payload"]
                if payload.get("schema") != SCHEMA:
                    raise ValueError("unsupported scientific-memory record schema")
                result.append(payload["record"])
        return result

    def build_index(self) -> ScientificMemoryIndex:
        """Build a retrieval index from a fully verified immutable event snapshot."""
        events = self.store.read_events(self.session_id)
        records = []
        for event in events:
            if event["event_type"] != EVENT_TYPE:
                continue
            payload = event["payload"]
            if payload.get("schema") != SCHEMA:
                raise ValueError("unsupported scientific-memory record schema")
            records.append(deepcopy(payload["record"]))

        def freeze_index(values: dict[str, list[int]]) -> dict[str, tuple[int, ...]]:
            return {key: tuple(indices) for key, indices in values.items()}

        by_type: dict[str, list[int]] = {}
        by_evidence: dict[str, list[int]] = {}
        by_parent: dict[str, list[int]] = {}
        by_superseded: dict[str, list[int]] = {}
        for position, item in enumerate(records):
            by_type.setdefault(item["record_type"], []).append(position)
            for evidence_ref in item["evidence_refs"]:
                by_evidence.setdefault(evidence_ref, []).append(position)
            for parent_id in item["parent_record_ids"]:
                by_parent.setdefault(parent_id, []).append(position)
            superseded_id = item.get("supersedes_record_id")
            if superseded_id is not None:
                by_superseded.setdefault(superseded_id, []).append(position)

        storage = self.store.verify(self.session_id)
        return ScientificMemoryIndex(
            session_id=self.session_id,
            head_digest=storage["head_digest"],
            records=tuple(records),
            by_record_type=freeze_index(by_type),
            by_evidence_ref=freeze_index(by_evidence),
            by_parent_record_id=freeze_index(by_parent),
            by_superseded_record_id=freeze_index(by_superseded),
        )

    def search(
        self,
        index: ScientificMemoryIndex,
        *,
        record_type: str | None = None,
        evidence_ref: str | None = None,
        parent_record_id: str | None = None,
        superseded_record_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve records by indexed exact fields; reject stale or foreign snapshots."""
        if not isinstance(index, ScientificMemoryIndex):
            raise TypeError("index must be a ScientificMemoryIndex")
        if index.session_id != self.session_id:
            raise ValueError("index belongs to a different research session")
        current = self.store.verify(self.session_id)
        if current["head_digest"] != index.head_digest:
            raise ValueError("scientific-memory index is stale; rebuild it")
        filters = []
        for value, mapping, label in (
            (record_type, index.by_record_type, "record_type"),
            (evidence_ref, index.by_evidence_ref, "evidence_ref"),
            (parent_record_id, index.by_parent_record_id, "parent_record_id"),
            (superseded_record_id, index.by_superseded_record_id, "superseded_record_id"),
        ):
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{label} filter must be a non-empty string")
                filters.append(set(mapping.get(value, ())))
        if not filters:
            positions = range(len(index.records))
        else:
            positions = sorted(set.intersection(*filters))
        return [deepcopy(index.records[position]) for position in positions]

    def append(self, record: ScientificMemoryRecord) -> dict[str, Any]:
        """Append a new immutable record; revisions are new records, never edits."""
        if not isinstance(record, ScientificMemoryRecord):
            raise TypeError("record must be ScientificMemoryRecord")
        errors = record.validate()
        if errors:
            raise ValueError("; ".join(errors))
        existing_events = self.store.read_events(self.session_id)
        existing = self.records()
        known_ids = {item["record_id"] for item in existing}
        if record.record_id in known_ids:
            raise ValueError(f"duplicate record_id: {record.record_id}")
        missing_parents = set(record.parent_record_ids) - known_ids
        if missing_parents:
            raise ValueError(f"unknown parent records: {sorted(missing_parents)}")
        if record.supersedes_record_id is not None and record.supersedes_record_id not in known_ids:
            raise ValueError("superseded record must already exist")
        stable_record = {
            "schema": SCHEMA,
            "record_id": record.record_id,
            "record_type": record.record_type,
            "content": dict(record.content),
            "evidence_refs": list(record.evidence_refs),
            "parent_record_ids": list(record.parent_record_ids),
            "supersedes_record_id": record.supersedes_record_id,
            "metadata": dict(record.metadata or {}),
        }
        # Canonicalization and digest validation are delegated to the durable store.
        sequence = len(existing_events)
        previous = existing_events[-1]["event_digest"] if existing_events else "0" * 64
        event = {
            "sequence": sequence,
            "event_type": EVENT_TYPE,
            "payload": {"schema": SCHEMA, "record": stable_record},
            "previous_digest": previous,
            "event_digest": "",
        }
        event["event_digest"] = event_digest(event)
        self.store.append_event(self.session_id, event)
        return stable_record

    def verify(self) -> dict[str, Any]:
        """Verify storage integrity and report record counts without judging truth."""
        storage = self.store.verify(self.session_id)
        records = self.records()
        return {
            "schema": "imia.scientific-memory-verification.v1",
            "session_id": self.session_id,
            "record_count": len(records),
            "record_types": {
                kind: sum(item["record_type"] == kind for item in records)
                for kind in sorted({item["record_type"] for item in records})
            },
            "storage_integrity": storage,
            "scientific_truth_established": False,
            "evidence_authenticity_established": False,
        }
