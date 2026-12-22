"""Execution attestation adapter. Authentication is supplied by a trusted caller."""
from dataclasses import dataclass
from typing import Callable
import json
from .evidence_policy import EvidencePolicy, evaluate_evidence
from .verification_provenance import VerificationProvenance
from .assumption_closure import Assumption

@dataclass(frozen=True)
class ExecutionStatement:
    provenance: VerificationProvenance
    roots: tuple[str, ...]
    assumptions: tuple[Assumption, ...]
    result_digest: str
    outcome: str

def statement_bytes(statement: ExecutionStatement) -> bytes:
    from dataclasses import asdict
    return json.dumps(asdict(statement), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")

def evaluate_attestation(statement: ExecutionStatement, attestation: bytes, *,
                         authenticate: Callable[[bytes, bytes], bool],
                         policy: EvidencePolicy, candidate_digest: str,
                         theorem_digest: str, producer_environment: str,
                         expected_result_digest: str) -> tuple[str, ...]:
    """Verifier must authenticate the exact bytes against caller-controlled trust roots."""
    import re
    errors = []
    if not attestation:
        errors.append("missing attestation")
    else:
        try:
            if authenticate(statement_bytes(statement), attestation) is not True:
                errors.append("authentication failed")
        except Exception:
            errors.append("authentication failed")
    if not re.fullmatch(r"[0-9a-f]{64}", statement.result_digest):
        errors.append("invalid result digest")
    if statement.result_digest != expected_result_digest:
        errors.append("result mismatch")
    if statement.outcome != "success":
        errors.append("execution not successful")
    errors.extend(evaluate_evidence(statement.provenance, policy=policy,
        candidate_digest=candidate_digest, theorem_digest=theorem_digest,
        producer_environment=producer_environment, roots=statement.roots,
        assumptions=statement.assumptions))
    return tuple(errors)
