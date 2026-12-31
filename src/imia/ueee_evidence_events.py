"""Fail-closed evidence and reproducibility event classification (E081-E089).

This adapter composes the existing content-addressed artifact store and
ResearchEventStore. It classifies supplied observations; it does not fetch
remote URIs, authenticate source identities, provision environments, or
promote claims.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from imia.millennium_artifact_store import verify_stored_artifact
from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventStore,
    canonical_json,
    event_digest,
)

_DISPOSITIONS = {
    "E081": "CONTINUE",
    "E082": "INCOMPLETE",
    "E083": "REJECT",
    "E084": "INCOMPLETE",
    "E085": "REVIEW",
    "E086": "REVIEW",
    "E087": "REVIEW",
    "E088": "REVIEW",
    "E089": "REVIEW",
}
_SHA256_LENGTH = 64
_MISSING = object()


class EvidenceEventError(ValueError):
    """Raised when an evidence observation is malformed or unbound."""


def _required_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceEventError(f"{name} is required")
    return value.strip()


def _aware_datetime(value: Any, name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceEventError(f"{name} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise EvidenceEventError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EvidenceEventError(f"{name} must include a timezone offset")
    return parsed


def _context(context: Mapping[str, Any]) -> dict[str, str]:
    if not isinstance(context, Mapping):
        raise EvidenceEventError("context must be a mapping")
    result = {
        "experiment_id": _required_text(context.get("experiment_id"), "experiment_id"),
        "source_component": _required_text(context.get("source_component"), "source_component"),
        "source_commit": _required_text(context.get("source_commit"), "source_commit"),
        "observed_at": _required_text(context.get("observed_at"), "observed_at"),
    }
    if len(result["source_commit"]) != 40 or any(
        char not in "0123456789abcdef" for char in result["source_commit"]
    ):
        raise EvidenceEventError("source_commit must be a lowercase full Git SHA")
    _aware_datetime(result["observed_at"], "observed_at")
    return result


def _event(
    event_id: str,
    context: Mapping[str, str],
    details: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "disposition": _DISPOSITIONS[event_id],
        "context": dict(context),
        "details": dict(details),
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "tect_x_governance": "REVIEW_REQUIRED",
    }


def _persist_events(
    store: ResearchEventStore,
    session_id: str,
    events: Sequence[Mapping[str, Any]],
) -> None:
    if not isinstance(store, ResearchEventStore):
        raise TypeError("event_store must be a ResearchEventStore")
    if not isinstance(session_id, str) or not session_id.strip():
        raise EvidenceEventError("session_id is required when event_store is supplied")
    history = store.read_events(session_id)
    previous = history[-1]["event_digest"] if history else ZERO_DIGEST
    records = []
    for payload in events:
        record = {
            "sequence": len(history) + len(records),
            "event_type": f"UEEE_{payload['event_id']}",
            "payload": dict(payload),
            "previous_digest": previous,
        }
        record["event_digest"] = event_digest(record)
        records.append(record)
        previous = record["event_digest"]
    if records:
        store.append_events(session_id, records)


def evaluate_evidence_reproducibility(
    *,
    context: Mapping[str, Any],
    required_artifact_ids: Sequence[str],
    artifact_manifests: Sequence[Mapping[str, Any]],
    artifact_store_dir: str | Path,
    retrieval_failures: Mapping[str, Mapping[str, Any]] | None = None,
    origin_assessments: Mapping[str, str] | None = None,
    chronology: Sequence[str] | None = None,
    environment_metadata: Mapping[str, Any] | None = None,
    required_environment_fields: Sequence[str] = (),
    dependency_lock_required: bool = False,
    lock_artifacts: Mapping[str, bytes] | None = None,
    stochastic_execution: bool = False,
    random_seed: int | str | None = None,
    rng_state_digest: str | None = None,
    event_store: ResearchEventStore | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Classify E081-E089 from caller-observed evidence without promotion.

    Retrieval is deliberately injected by the caller: this function never
    accesses the network. An unavailable URI is distinct from a missing
    artifact, and byte integrity is distinct from origin authenticity.
    """
    bound_context = _context(context)
    if not isinstance(required_artifact_ids, (list, tuple)):
        raise EvidenceEventError("required_artifact_ids must be a sequence")
    required = list(required_artifact_ids)
    if any(not isinstance(item, str) or not item.strip() for item in required):
        raise EvidenceEventError("required artifact IDs must be non-empty strings")
    if len(required) != len(set(required)):
        raise EvidenceEventError("required artifact IDs must be unique")
    if not isinstance(artifact_manifests, (list, tuple)):
        raise EvidenceEventError("artifact_manifests must be a sequence")
    manifests: dict[str, Mapping[str, Any]] = {}
    for manifest in artifact_manifests:
        if not isinstance(manifest, Mapping):
            raise EvidenceEventError("each artifact manifest must be a mapping")
        artifact_id = _required_text(manifest.get("artifact_id"), "artifact_id")
        if artifact_id in manifests:
            raise EvidenceEventError(f"duplicate artifact manifest: {artifact_id}")
        manifests[artifact_id] = manifest

    failures = retrieval_failures or {}
    origins = origin_assessments or {}
    events: list[dict[str, Any]] = []
    verified_ids: list[str] = []
    missing_ids: list[str] = []
    inaccessible_ids: list[str] = []
    mismatches: list[dict[str, Any]] = []

    for artifact_id in required:
        manifest = manifests.get(artifact_id)
        if manifest is None:
            failure = failures.get(artifact_id)
            if failure is not None:
                uri = _required_text(failure.get("uri"), "retrieval failure URI")
                inaccessible_ids.append(artifact_id)
                events.append(_event("E084", bound_context, {
                    "artifact_id": artifact_id,
                    "uri": uri,
                    "attempt_count": failure.get("attempt_count"),
                    "transport_status": failure.get("transport_status"),
                    "diagnostic": failure.get("diagnostic"),
                    "origin_absence_inferred": False,
                }))
            else:
                missing_ids.append(artifact_id)
                events.append(_event("E082", bound_context, {
                    "artifact_id": artifact_id,
                    "retrieval_result": "NOT_AVAILABLE",
                    "digest": None,
                }))
            continue
        try:
            verification = verify_stored_artifact(dict(manifest), store_dir=artifact_store_dir)
        except (OSError, TypeError, ValueError) as exc:
            verification = {"valid": False, "error": type(exc).__name__}
        if verification.get("valid") is not True:
            mismatch = {
                "artifact_id": artifact_id,
                "expected_sha256": manifest.get("sha256"),
                "actual_sha256": verification.get("actual_sha256"),
                "verification_error": verification.get("error"),
            }
            mismatches.append(mismatch)
            events.append(_event("E083", bound_context, mismatch))
        else:
            verified_ids.append(artifact_id)

    if required and len(verified_ids) == len(required):
        events.insert(0, _event("E081", bound_context, {
            "required_artifact_ids": required,
            "verified_artifact_ids": verified_ids,
            "all_digests_valid": True,
        }))

    for artifact_id in required:
        # Origin can only be assessed for an artifact that was actually
        # obtained. A missing/inaccessible artifact is not also classified as
        # an untrusted origin.
        if artifact_id not in manifests:
            continue
        assessment = origins.get(artifact_id, "UNKNOWN")
        if assessment not in {"TRUSTED", "UNTRUSTED", "UNKNOWN"}:
            raise EvidenceEventError(
                f"origin assessment for {artifact_id!r} must be TRUSTED, UNTRUSTED, or UNKNOWN"
            )
        if assessment != "TRUSTED":
            events.append(_event("E085", bound_context, {
                "artifact_id": artifact_id,
                "origin_assessment": assessment,
                "byte_integrity_assessed_separately": artifact_id in verified_ids,
                "authenticity_established": False,
            }))

    chronology_values = list(chronology or [])
    parsed_times: list[datetime] = []
    chronology_error = None
    try:
        parsed_times = [
            _aware_datetime(value, f"chronology[{index}]")
            for index, value in enumerate(chronology_values)
        ]
        if any(right < left for left, right in zip(parsed_times, parsed_times[1:])):
            chronology_error = "NON_MONOTONIC_SEQUENCE"
    except EvidenceEventError as exc:
        chronology_error = str(exc)
    if chronology_error:
        events.append(_event("E086", bound_context, {
            "timestamps": chronology_values,
            "chronology_error": chronology_error,
            "original_timestamps_preserved": True,
        }))

    metadata = environment_metadata or {}
    if not isinstance(metadata, Mapping):
        raise EvidenceEventError("environment_metadata must be a mapping")
    missing_fields = [
        field for field in required_environment_fields
        if field not in metadata or metadata[field] is None or metadata[field] == ""
    ]
    if missing_fields:
        events.append(_event("E087", bound_context, {
            "missing_environment_fields": list(missing_fields),
            "environment_metadata_present": True,
        }))

    if not isinstance(dependency_lock_required, bool):
        raise EvidenceEventError("dependency_lock_required must be boolean")
    locks = lock_artifacts or {}
    if not isinstance(locks, Mapping) or any(
        not isinstance(name, str) or not name.strip() or not isinstance(data, bytes)
        for name, data in locks.items()
    ):
        raise EvidenceEventError("lock_artifacts must map non-empty names to bytes")
    lock_manifest = {
        name: {"byte_count": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        for name, data in sorted(locks.items())
    }
    if dependency_lock_required and not lock_manifest:
        events.append(_event("E088", bound_context, {
            "dependency_lock_required": True,
            "lock_artifacts": {},
            "reproducibility_limited": True,
        }))

    if not isinstance(stochastic_execution, bool):
        raise EvidenceEventError("stochastic_execution must be boolean")
    seed_present = (
        isinstance(random_seed, int) and not isinstance(random_seed, bool)
        or isinstance(random_seed, str) and bool(random_seed.strip())
    )
    rng_digest_valid = (
        isinstance(rng_state_digest, str)
        and len(rng_state_digest) == _SHA256_LENGTH
        and all(char in "0123456789abcdef" for char in rng_state_digest)
    )
    if stochastic_execution and not (seed_present or rng_digest_valid):
        events.append(_event("E089", bound_context, {
            "stochastic_execution": True,
            "seed_present": False,
            "rng_state_digest_present": False,
            "nondeterminism_limitation": True,
        }))

    if event_store is not None:
        _persist_events(event_store, session_id or "", events)

    return {
        "events": events,
        "verified_artifact_ids": verified_ids,
        "missing_artifact_ids": missing_ids,
        "inaccessible_artifact_ids": inaccessible_ids,
        "digest_mismatches": mismatches,
        "dependency_lock_manifest": lock_manifest,
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "tect_x_governance": "REVIEW_REQUIRED",
        "scientific_truth_established": False,
    }
