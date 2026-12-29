"""Versioned, non-promoting contract for cross-module assurance handoffs.

The envelope makes module outputs traceable and reviewable. It does not prove
that evidence is authentic, sufficient, independent, or scientifically valid.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
import re
from typing import Any, Mapping

_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_VALIDATION = {
    "NOT_RUN",
    "UNIT_TESTED",
    "INDEPENDENTLY_CROSS_CHECKED",
    "INDEPENDENTLY_REPRODUCED",
    "FORMALLY_VERIFIED",
    "FAILED",
    "UNKNOWN",
}


def _canonical_json(value: Any) -> bytes:
    """Serialize JSON-compatible values deterministically and reject NaN/Infinity."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


@dataclass(frozen=True)
class AssuranceEnvelope:
    """Immutable handoff record emitted by an IMIA module.

    Digests bind the declared input/output payloads; evidence references are
    identifiers, not proof that the referenced evidence is trustworthy.
    """

    envelope_id: str
    module_id: str
    contract_version: str
    input_digest: str
    output_digest: str
    validation_status: str = "NOT_RUN"
    evidence_refs: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in ("envelope_id", "module_id", "contract_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        for name in ("input_digest", "output_digest"):
            value = getattr(self, name)
            if not isinstance(value, str) or not _DIGEST_RE.fullmatch(value):
                errors.append(f"{name} must be a lowercase SHA-256 hex digest")
        if (not isinstance(self.validation_status, str)
                or self.validation_status not in _ALLOWED_VALIDATION):
            errors.append("validation_status is not a supported assurance status")
        for name in ("evidence_refs", "assumptions", "limitations"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                errors.append(f"{name} must be a tuple of non-empty strings")
        try:
            if not isinstance(self.metadata, Mapping):
                raise TypeError("metadata must be a mapping")
            _canonical_json(dict(self.metadata))
        except (TypeError, ValueError):
            errors.append("metadata must contain finite JSON-compatible values")
        return errors

    def digest(self) -> str:
        """Return the canonical digest of this envelope, excluding no fields."""
        errors = self.validate()
        if errors:
            raise ValueError("; ".join(errors))
        payload = {
            "envelope_id": self.envelope_id,
            "module_id": self.module_id,
            "contract_version": self.contract_version,
            "input_digest": self.input_digest,
            "output_digest": self.output_digest,
            "validation_status": self.validation_status,
            "evidence_refs": self.evidence_refs,
            "assumptions": self.assumptions,
            "limitations": self.limitations,
            "metadata": dict(self.metadata),
        }
        return sha256(_canonical_json(payload)).hexdigest()


def payload_digest(payload: Any) -> str:
    """Digest a JSON-compatible module input or output payload."""
    return sha256(_canonical_json(payload)).hexdigest()


def create_envelope(
    *,
    envelope_id: str,
    module_id: str,
    contract_version: str,
    input_payload: Any,
    output_payload: Any,
    validation_status: str = "NOT_RUN",
    evidence_refs: tuple[str, ...] = (),
    assumptions: tuple[str, ...] = (),
    limitations: tuple[str, ...] = (),
    metadata: Mapping[str, Any] | None = None,
) -> AssuranceEnvelope:
    """Create and validate a deterministic, non-authorizing module handoff."""
    envelope = AssuranceEnvelope(
        envelope_id=envelope_id,
        module_id=module_id,
        contract_version=contract_version,
        input_digest=payload_digest(input_payload),
        output_digest=payload_digest(output_payload),
        validation_status=validation_status,
        evidence_refs=evidence_refs,
        assumptions=assumptions,
        limitations=limitations,
        metadata={} if metadata is None else dict(metadata),
    )
    errors = envelope.validate()
    if errors:
        raise ValueError("; ".join(errors))
    return envelope
