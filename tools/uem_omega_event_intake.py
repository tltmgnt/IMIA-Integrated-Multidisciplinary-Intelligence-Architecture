"""Fail-closed intake for UEM-Ω observations.

This module creates noncanonical candidate records only. It does not approve
semantic mappings, assert runtime coverage, or make TECT-X decisions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json
from typing import Any
from uuid import uuid4

DISCOVERY_CLASSES = {
    "KNOWN", "UNKNOWN", "COMPOUND", "EMERGENT", "ADVERSARIAL",
    "TEMPORAL", "DISTRIBUTED", "EPISTEMIC", "GOVERNANCE", "META_ASSURANCE",
}
TRUST_STATES = {"TRUSTED", "UNKNOWN", "UNTRUSTED"}
SEVERITIES = {"S0", "S1", "S2", "S3", "S4"}


class EventIntakeError(ValueError):
    """Raised when an observation violates the intake contract."""


@dataclass(frozen=True)
class EventCandidate:
    candidate_id: str
    source_id: str
    observed_at: str
    source_trust: str
    severity: str
    description: str
    candidate_class: str
    semantic_review_status: str
    evidence_refs: tuple[str, ...]
    disposition: str
    disposition_reasons: tuple[str, ...]
    canonical_event_id: None = None
    operational_scenario_id: None = None
    coverage_status: str = "NOT_ASSESSED"
    tect_x_decision: str = "NOT_EVALUATED"
    record_sha256: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible record."""
        value = asdict(self)
        value["evidence_refs"] = list(self.evidence_refs)
        value["disposition_reasons"] = list(self.disposition_reasons)
        return value


def _nonempty_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EventIntakeError(f"{field} must be a non-empty string")
    return value.strip()


def _timestamp(value: Any) -> str:
    raw = _nonempty_text(value, "observed_at")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise EventIntakeError("observed_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EventIntakeError("observed_at must include an explicit timezone")
    return parsed.isoformat()


def ingest_observation(payload: Any) -> EventCandidate:
    """Validate and quarantine/route one observation without promoting claims."""
    if not isinstance(payload, dict):
        raise EventIntakeError("observation must be a JSON object")

    source_id = _nonempty_text(payload.get("source_id"), "source_id")
    observed_at = _timestamp(payload.get("observed_at"))
    description = _nonempty_text(payload.get("description"), "description")

    source_trust = payload.get("source_trust")
    if not isinstance(source_trust, str) or source_trust not in TRUST_STATES:
        raise EventIntakeError(f"source_trust must be one of {sorted(TRUST_STATES)}")
    severity = payload.get("severity")
    if not isinstance(severity, str) or severity not in SEVERITIES:
        raise EventIntakeError(f"severity must be one of {sorted(SEVERITIES)}")

    candidate_class = payload.get("candidate_class", "UNKNOWN")
    if not isinstance(candidate_class, str) or candidate_class not in DISCOVERY_CLASSES:
        raise EventIntakeError("candidate_class is not a supported discovery class")

    evidence = payload.get("evidence_refs", [])
    if not isinstance(evidence, list) or any(
        not isinstance(item, str) or not item.strip() for item in evidence
    ):
        raise EventIntakeError("evidence_refs must be a list of non-empty strings")
    evidence_refs = tuple(item.strip() for item in evidence)
    if len(evidence_refs) != len(set(evidence_refs)):
        raise EventIntakeError("evidence_refs must not contain duplicates")

    reasons: list[str] = []
    if source_trust != "TRUSTED":
        reasons.append("source trust is unresolved or untrusted")
    if not evidence_refs:
        reasons.append("no evidence references supplied")
    if candidate_class in {"UNKNOWN", "EMERGENT", "ADVERSARIAL"}:
        reasons.append("candidate semantics require review")
    if severity == "S4":
        reasons.append("critical severity requires escalation")

    disposition = "QUARANTINE" if reasons else "REVIEW_REQUIRED"
    candidate = EventCandidate(
        candidate_id=f"candidate:{uuid4()}",
        source_id=source_id,
        observed_at=observed_at,
        source_trust=source_trust,
        severity=severity,
        description=description,
        candidate_class=candidate_class,
        semantic_review_status="NOT_REVIEWED",
        evidence_refs=evidence_refs,
        disposition=disposition,
        disposition_reasons=tuple(reasons),
    )
    serialized = json.dumps(candidate.to_dict(), sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return EventCandidate(**{**asdict(candidate), "record_sha256": digest})


def verify_record_digest(record: EventCandidate) -> bool:
    """Verify record integrity; this is not an authenticity signature."""
    if not isinstance(record, EventCandidate):
        return False
    expected = record.record_sha256
    unsigned = EventCandidate(**{**asdict(record), "record_sha256": ""})
    serialized = json.dumps(unsigned.to_dict(), sort_keys=True, separators=(",", ":"))
    actual = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return bool(expected) and expected == actual
