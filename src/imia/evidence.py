"""Typed evidence records with explicit provenance fields.

This contract records provenance metadata; it does not certify source authenticity
or determine whether evidence logically supports a claim.
"""
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json

@dataclass
class EvidenceRecord:
    evidence_id: str
    source_id: str
    locator: str
    evidence_type: str
    collected_at: str
    method: str
    description: str = ""
    source_version: str = ""
    license: str = ""
    transformations: list[str] = field(default_factory=list)
    reviewer: str = ""
    metadata: dict = field(default_factory=dict)

    def validate(self) -> list[str]:
        errors = []
        for name in ("evidence_id", "source_id", "locator", "evidence_type", "collected_at", "method"):
            if not getattr(self, name).strip():
                errors.append(f"{name} must not be empty")
        try:
            datetime.fromisoformat(self.collected_at.replace("Z", "+00:00"))
        except ValueError:
            errors.append("collected_at must be an ISO-8601 timestamp")
        return errors

    def digest(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return sha256(payload.encode("utf-8")).hexdigest()

    @classmethod
    def now(cls, **kwargs):
        return cls(collected_at=datetime.now(timezone.utc).isoformat(), **kwargs)
