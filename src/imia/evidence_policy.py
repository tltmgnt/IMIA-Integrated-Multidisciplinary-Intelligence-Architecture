"""Policy checks for declared evidence; authentication is external."""
from dataclasses import dataclass
from .verification_provenance import VerificationProvenance, provenance_errors
from .assumption_closure import Assumption, check_closure

@dataclass(frozen=True)
class EvidencePolicy:
    toolchain: str
    dependency_digest: str
    environments: frozenset[str]
    trusted_assumptions: frozenset[str]

def evaluate_evidence(record: VerificationProvenance, *, policy: EvidencePolicy,
                      candidate_digest: str, theorem_digest: str,
                      producer_environment: str, roots: tuple[str, ...],
                      assumptions: tuple[Assumption, ...]) -> tuple[str, ...]:
    errors = list(provenance_errors(record, candidate_digest=candidate_digest,
                  theorem_digest=theorem_digest, producer_environment=producer_environment,
                  allowed_environments=policy.environments))
    if not policy.toolchain or record.toolchain != policy.toolchain:
        errors.append("toolchain policy mismatch")
    if not policy.dependency_digest or record.dependency_digest != policy.dependency_digest:
        errors.append("dependency policy mismatch")
    errors.extend(check_closure(roots, assumptions, policy.trusted_assumptions).errors)
    return tuple(errors)
