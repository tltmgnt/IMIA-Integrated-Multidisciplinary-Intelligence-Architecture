"""Compare declared execution identities with a caller-trusted obligation mapping."""
from dataclasses import dataclass
import re
from .execution_attestation import ExecutionStatement
from .execution_assessment import assess_execution
from .obligation_assessment import assess_obligation, ObligationAssessment
from .proof_obligations import Obligation


@dataclass(frozen=True)
class ObligationBinding:
    obligation_id: str
    source_sha256: str
    candidate_digest: str
    theorem_digest: str
    result_digest: str


@dataclass(frozen=True)
class CorrespondenceResult:
    matches: bool
    errors: tuple[str, ...]
    assessment: ObligationAssessment | None = None
    proof_validity: str = "NOT_ASSESSED"


def assess_correspondence(items: list[Obligation], binding: ObligationBinding,
                          statement: ExecutionStatement, *,
                          trusted_assumptions: frozenset[str]) -> CorrespondenceResult:
    """Check against a caller-established mapping, not a proof certificate.

    The caller must independently establish that the theorem formalizes the
    obligation and that the statement and binding are trustworthy.
    """
    errors = []
    for label in ("source_sha256", "candidate_digest", "theorem_digest", "result_digest"):
        if not re.fullmatch(r"[0-9a-f]{64}", getattr(binding, label)):
            errors.append("invalid binding " + label)
    matches = [item for item in items if item.id == binding.obligation_id]
    if len(matches) != 1:
        errors.append("obligation identity not unique or missing")
    elif matches[0].source_sha256 != binding.source_sha256:
        errors.append("source mismatch")
    execution = assess_execution(statement, candidate_digest=binding.candidate_digest,
                                 theorem_digest=binding.theorem_digest,
                                 result_digest=binding.result_digest,
                                 trusted_assumptions=trusted_assumptions)
    errors.extend(execution.errors)
    assessment = assess_obligation(items, binding.obligation_id, execution)
    errors.extend(assessment.errors)
    return CorrespondenceResult(not errors, tuple(errors), assessment)
