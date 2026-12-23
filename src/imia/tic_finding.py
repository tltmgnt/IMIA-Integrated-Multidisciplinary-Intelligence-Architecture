"""Versioned, provenance-aware records for Topological Intelligence Core findings.

A finding is a computational record, not a scientific conclusion. Its references
must resolve in the surrounding evidence system before it is treated as auditable.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from hashlib import sha256
import json
from math import isfinite
from typing import Any

TIC_FINDING_SCHEMA = "imia.tic-finding.v1"
INTERPRETATION_STATES = frozenset({
    "MISSING_FROM_MODEL", "NOT_YET_OBSERVED", "CONTRADICTED_BY_EVIDENCE",
    "HYPOTHESIZED", "COMPUTATIONALLY_SUPPORTED", "FORMALLY_VERIFIED",
    "EXPERIMENTALLY_SUPPORTED", "INDEPENDENTLY_REPLICATED",
})
UNCERTAINTY_STATES = frozenset({"UNKNOWN", "DECLARED", "BOUNDED", "CALIBRATED"})


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def canonical_finding_digest(value: Any) -> str:
    """Return a deterministic SHA-256 digest of JSON-compatible data."""
    return sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _is_sha256(value: Any) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(char in "0123456789abcdef" for char in value))


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class TICFinding:
    """Immutable v1 finding envelope with explicit computational provenance.

    JSON-like payloads are retained as supplied; callers should treat them as
    immutable after construction. digest() hashes the complete serialized record.
    """
    finding_id: str
    created_at: str
    observed_structure_ref: str
    target_structure_ref: str
    dataset_ref: str
    dataset_sha256: str
    observation_refs: tuple[str, ...]
    filtration: dict[str, Any]
    backend: dict[str, Any]
    result: dict[str, Any]
    uncertainty: dict[str, Any]
    evidence_refs: tuple[str, ...] = ()
    interpretation_status: str = "HYPOTHESIZED"
    provenance: dict[str, Any] = field(default_factory=dict)
    schema: str = TIC_FINDING_SCHEMA

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.schema != TIC_FINDING_SCHEMA:
            errors.append("unsupported TIC finding schema")
        for name in ("finding_id", "created_at", "observed_structure_ref",
                     "target_structure_ref", "dataset_ref"):
            if not _nonempty(getattr(self, name)):
                errors.append(f"{name} must be a non-empty string")
        if _nonempty(self.created_at):
            try:
                parsed = datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
                if parsed.tzinfo is None or parsed.utcoffset() is None:
                    errors.append("created_at must include a timezone")
            except ValueError:
                errors.append("created_at must be an ISO-8601 timestamp")
        if not _is_sha256(self.dataset_sha256):
            errors.append("dataset_sha256 must be a lowercase SHA-256 digest")
        for name in ("observation_refs", "evidence_refs"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not _nonempty(x) for x in values):
                errors.append(f"{name} must be a tuple of non-empty references")
            elif len(values) != len(set(values)):
                errors.append(f"{name} must not contain duplicate references")
        for name in ("filtration", "backend", "result", "uncertainty", "provenance"):
            value = getattr(self, name)
            if not isinstance(value, dict):
                errors.append(f"{name} must be an object")
                continue
            try:
                _canonical_json(value)
            except (TypeError, ValueError):
                errors.append(f"{name} must contain finite JSON-compatible values")
        if isinstance(self.filtration, dict):
            for key in ("metric", "construction", "max_dimension"):
                if key not in self.filtration:
                    errors.append(f"filtration.{key} is required")
            if "metric" in self.filtration and not _nonempty(self.filtration["metric"]):
                errors.append("filtration.metric must be a non-empty string")
            if "construction" in self.filtration and not _nonempty(self.filtration["construction"]):
                errors.append("filtration.construction must be a non-empty string")
            dimension = self.filtration.get("max_dimension")
            if dimension is not None and (
                isinstance(dimension, bool) or not isinstance(dimension, int) or dimension < 0
            ):
                errors.append("filtration.max_dimension must be a non-negative integer or null")
        if isinstance(self.backend, dict):
            for key in ("name", "version"):
                if not _nonempty(self.backend.get(key)):
                    errors.append(f"backend.{key} must be a non-empty string")
        if isinstance(self.result, dict):
            if "output_sha256" not in self.result or not _is_sha256(self.result["output_sha256"]):
                errors.append("result.output_sha256 must be a lowercase SHA-256 digest")
            if "payload" not in self.result:
                errors.append("result.payload is required")
        if isinstance(self.uncertainty, dict):
            state = self.uncertainty.get("status")
            if state not in UNCERTAINTY_STATES:
                errors.append("uncertainty.status must explicitly declare its state")
            if state == "UNKNOWN" and self.uncertainty.get("details") not in (None, {}, ""):
                errors.append("unknown uncertainty cannot include asserted details")
            if state != "UNKNOWN" and not self.uncertainty.get("details"):
                errors.append("declared uncertainty requires details")
        if self.interpretation_status not in INTERPRETATION_STATES:
            errors.append("unsupported interpretation_status")
        if self.interpretation_status in {"FORMALLY_VERIFIED", "EXPERIMENTALLY_SUPPORTED",
                                          "INDEPENDENTLY_REPLICATED"} and not self.evidence_refs:
            errors.append("evidence_refs are required for verified or supported statuses")
        return sorted(errors)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["observation_refs"] = list(self.observation_refs)
        data["evidence_refs"] = list(self.evidence_refs)
        return data

    def digest(self) -> str:
        """Hash the complete record; this is integrity metadata, not authentication."""
        return canonical_finding_digest(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TICFinding":
        if not isinstance(data, dict):
            raise ValueError("TIC finding must be an object")
        values = dict(data)
        values["observation_refs"] = tuple(values.get("observation_refs", ()))
        values["evidence_refs"] = tuple(values.get("evidence_refs", ()))
        finding = cls(**values)
        errors = finding.validate()
        if errors:
            raise ValueError("invalid TIC finding: " + "; ".join(errors))
        return finding


def validate_tic_finding(finding: TICFinding) -> dict[str, Any]:
    """Return a fail-closed validation report without resolving external references."""
    if not isinstance(finding, TICFinding):
        raise TypeError("finding must be a TICFinding")
    errors = finding.validate()
    return {
        "schema": TIC_FINDING_SCHEMA,
        "finding_id": finding.finding_id,
        "valid": not errors,
        "errors": errors,
        "digest": finding.digest() if not errors else None,
        "external_references_resolved": False,
        "scientific_truth_established": False,
    }
