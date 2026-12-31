"""Fail-closed replay comparison and independence event classification (E090-E095).

Consumes caller-captured replay records. Matching outputs are replay evidence,
not independent execution or scientific acceptance. Raw outputs for discrepancies
are retained in the existing content-addressed artifact store.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from imia.millennium_artifact_store import ingest_artifact_file
from imia.research_event_store import ZERO_DIGEST, ResearchEventStore, event_digest

_DISPOSITIONS = {
    "E090": "REPRODUCED",
    "E091": "DISCREPANCY",
    "E092": "LIMITED",
    "E093": "LIMITED",
    "E094": "LIMITED",
    "E095": "FURTHER_TESTING",
}


class ReplayEvidenceError(ValueError):
    """Raised when replay evidence is malformed or not bound to its inputs."""


def _text(record: Mapping[str, Any], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ReplayEvidenceError(f"{field} must be a non-empty string")
    return value.strip()


def _digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(
        char not in "0123456789abcdef" for char in value
    ):
        raise ReplayEvidenceError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _canonical_output(raw: bytes, policy: str) -> bytes:
    if policy == "EXACT_BYTES_V1":
        return raw
    if policy == "CANONICAL_JSON_V1":
        try:
            value = json.loads(raw)
            return json.dumps(
                value, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False,
            ).encode("utf-8")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
            raise ReplayEvidenceError("output is invalid under CANONICAL_JSON_V1") from exc
    raise ReplayEvidenceError("comparison_policy must be EXACT_BYTES_V1 or CANONICAL_JSON_V1")


def _persist(store: ResearchEventStore, session_id: str, events: list[dict[str, Any]]) -> None:
    if not isinstance(store, ResearchEventStore):
        raise TypeError("event_store must be a ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ReplayEvidenceError("session_id is required with event_store")
    history = store.read_events(session_id)
    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    records = []
    for event in events:
        record = {
            "sequence": len(history) + len(records),
            "event_type": f"UEEE_{event['event_id']}",
            "payload": event,
            "previous_digest": previous,
        }
        record["event_digest"] = event_digest(record)
        records.append(record)
        previous = record["event_digest"]
    if records:
        store.append_events(session_id, records)


def _retain_output(
    raw: bytes, *, artifact_store_dir: str | Path, artifact_id: str,
    source_commit: str, source_component: str,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="imia-replay-evidence-") as directory:
        path = Path(directory) / "output.bin"
        path.write_bytes(raw)
        return ingest_artifact_file(
            path, artifact_store_dir, artifact_id=artifact_id, kind="replay_output",
            source_url=f"https://evidence.invalid/{artifact_id}",
            source_revision=f"git:{source_commit}", media_type="application/octet-stream",
        )


def evaluate_replay_pair(
    *,
    context: Mapping[str, Any],
    primary: Mapping[str, Any],
    replay: Mapping[str, Any],
    comparison_policy: str,
    artifact_store_dir: str | Path,
    event_store: ResearchEventStore | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Compare two captured runs and emit E090-E095 observations.

    Required record fields: source_commit, input_digest, output_bytes,
    implementation_digest, operator_id, environment_fingerprint, status.
    Identity fields are declarations unless authenticated by an external system.
    """
    if not isinstance(context, Mapping):
        raise ReplayEvidenceError("context must be a mapping")
    experiment_id = _text(context, "experiment_id")
    source_component = _text(context, "source_component")
    source_commit = _text(context, "source_commit")
    if len(source_commit) != 40 or any(c not in "0123456789abcdef" for c in source_commit):
        raise ReplayEvidenceError("source_commit must be a lowercase full Git SHA")
    if not isinstance(primary, Mapping) or not isinstance(replay, Mapping):
        raise ReplayEvidenceError("primary and replay must be mappings")

    required = ("source_commit", "input_digest", "implementation_digest",
                "operator_id", "environment_fingerprint", "status")
    for label, record in (("primary", primary), ("replay", replay)):
        for field in required:
            _text(record, field) if field not in ("input_digest", "implementation_digest") else _digest(record.get(field), f"{label}.{field}")
        if record.get("source_commit") != source_commit:
            raise ReplayEvidenceError(f"{label} source_commit does not match context")
        if not isinstance(record.get("output_bytes"), bytes):
            raise ReplayEvidenceError(f"{label}.output_bytes must be bytes")

    events: list[dict[str, Any]] = []

    def emit(event_id: str, details: dict[str, Any]) -> None:
        events.append({
            "event_id": event_id, "disposition": _DISPOSITIONS[event_id],
            "context": {"experiment_id": experiment_id, "source_component": source_component,
                        "source_commit": source_commit},
            "details": details, "claim_state_transition": "NONE",
            "evidence_promotion": "NOT_AUTHORIZED", "tect_x_governance": "REVIEW_REQUIRED",
        })

    same_inputs = primary["input_digest"] == replay["input_digest"]
    if not same_inputs:
        emit("E095", {
            "reason": "INPUT_BINDING_MISMATCH",
            "primary_input_digest": primary["input_digest"],
            "replay_input_digest": replay["input_digest"],
            "primary_status": primary["status"], "replay_status": replay["status"],
            "raw_outputs_compared": False,
            "retry_linkage": "REQUIRES_EXPLICIT_ATTEMPT_LINK",
        })
    elif primary["status"] != "COMPLETED" or replay["status"] != "COMPLETED":
        emit("E095", {
            "primary_status": primary["status"], "replay_status": replay["status"],
            "primary_partial_output_sha256": hashlib.sha256(primary["output_bytes"]).hexdigest(),
            "replay_partial_output_sha256": hashlib.sha256(replay["output_bytes"]).hexdigest(),
            "primary_partial_output_bytes": len(primary["output_bytes"]),
            "replay_partial_output_bytes": len(replay["output_bytes"]),
            "attempt_ids": [primary.get("run_id"), replay.get("run_id")],
            "retry_linkage": "REQUIRES_EXPLICIT_ATTEMPT_LINK",
        })
    else:
        primary_raw = primary["output_bytes"]
        replay_raw = replay["output_bytes"]
        left = _canonical_output(primary_raw, comparison_policy)
        right = _canonical_output(replay_raw, comparison_policy)
        left_digest = hashlib.sha256(primary_raw).hexdigest()
        right_digest = hashlib.sha256(replay_raw).hexdigest()
        if left == right:
            emit("E090", {
                "comparison_policy": comparison_policy,
                "primary_raw_sha256": left_digest, "replay_raw_sha256": right_digest,
                "canonical_output_sha256": hashlib.sha256(left).hexdigest(),
                "same_input_digest": True, "raw_outputs_preserved_by_digest": True,
                "replay_match_only": True,
            })
        else:
            p = _retain_output(primary_raw, artifact_store_dir=artifact_store_dir,
                               artifact_id=f"{experiment_id}-primary-{left_digest[:12]}",
                               source_commit=source_commit, source_component=source_component)
            r = _retain_output(replay_raw, artifact_store_dir=artifact_store_dir,
                               artifact_id=f"{experiment_id}-replay-{right_digest[:12]}",
                               source_commit=source_commit, source_component=source_component)
            emit("E091", {
                "comparison_policy": comparison_policy,
                "primary_raw_sha256": left_digest, "replay_raw_sha256": right_digest,
                "primary_artifact": p, "replay_artifact": r,
                "structured_diff": {"kind": "BYTE_OR_CANONICAL_VALUE_MISMATCH",
                                    "primary_length": len(primary_raw),
                                    "replay_length": len(replay_raw)},
                "dependent_promotion_quarantined": True,
            })

    if primary.get("operator_id") == replay.get("operator_id"):
        emit("E092", {"primary_operator_id": primary["operator_id"],
                      "replay_operator_id": replay["operator_id"], "independence": "NOT_ESTABLISHED"})
    if primary.get("implementation_digest") == replay.get("implementation_digest"):
        emit("E093", {"primary_implementation_digest": primary["implementation_digest"],
                      "replay_implementation_digest": replay["implementation_digest"],
                      "independence": "NOT_ESTABLISHED"})
    if primary.get("environment_fingerprint") == replay.get("environment_fingerprint"):
        emit("E094", {"primary_environment_fingerprint": primary["environment_fingerprint"],
                      "replay_environment_fingerprint": replay["environment_fingerprint"],
                      "independence": "NOT_ESTABLISHED"})

    if event_store is not None:
        _persist(event_store, session_id or "", events)
    return {
        "events": events, "replay_outputs_match": any(e["event_id"] == "E090" for e in events),
        "discrepancy": any(e["event_id"] == "E091" for e in events),
        "claim_state_transition": "NONE", "evidence_promotion": "NOT_AUTHORIZED",
        "independent_reproduction_verified": False, "scientific_truth_established": False,
        "tect_x_governance": "REVIEW_REQUIRED",
    }
