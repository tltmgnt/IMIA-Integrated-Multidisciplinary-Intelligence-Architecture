"""Metadata checks only: provenance is not authentication or proof."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class VerificationProvenance:
    candidate_digest: str
    theorem_digest: str
    toolchain: str
    dependency_digest: str
    environment_id: str
    run_id: str

def provenance_errors(record: VerificationProvenance, *, candidate_digest: str,
                      theorem_digest: str, producer_environment: str,
                      allowed_environments: frozenset[str]) -> tuple[str, ...]:
    errors = []
    for field in ("candidate_digest", "theorem_digest", "dependency_digest"):
        if not re.fullmatch(r"[0-9a-f]{64}", getattr(record, field)):
            errors.append("invalid " + field)
    if record.candidate_digest != candidate_digest:
        errors.append("candidate mismatch")
    if record.theorem_digest != theorem_digest:
        errors.append("theorem mismatch")
    if not record.toolchain.strip() or not record.run_id.strip():
        errors.append("missing toolchain or run id")
    if not producer_environment or not record.environment_id.strip():
        errors.append("missing environment identity")
    if record.environment_id == producer_environment:
        errors.append("same environment")
    if record.environment_id not in allowed_environments:
        errors.append("environment not allowed")
    return tuple(errors)
