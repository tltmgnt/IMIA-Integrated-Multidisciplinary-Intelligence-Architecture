"""Assess mathematical execution metadata without promoting it to proof."""
from dataclasses import dataclass
import re
from .assumption_closure import check_closure
from .execution_attestation import ExecutionStatement


@dataclass(frozen=True)
class ExecutionAssessment:
    consistent: bool
    errors: tuple[str, ...]
    reachable_assumptions: tuple[str, ...]
    proof_validity: str = "NOT_ASSESSED"


def assess_execution(statement: ExecutionStatement, *, candidate_digest: str,
                     theorem_digest: str, result_digest: str,
                     trusted_assumptions: frozenset[str]) -> ExecutionAssessment:
    """Check declared identities and assumption closure against caller expectations.

    This is a metadata consistency check, not proof verification or evidence
    authentication. The caller must establish the provenance of all inputs.
    """
    errors = []
    for label, expected, actual in (
        ("candidate", candidate_digest, statement.provenance.candidate_digest),
        ("theorem", theorem_digest, statement.provenance.theorem_digest),
        ("result", result_digest, statement.result_digest),
    ):
        if not re.fullmatch(r"[0-9a-f]{64}", expected):
            errors.append("invalid expected " + label + " digest")
        if actual != expected:
            errors.append(label + " mismatch")
    if statement.outcome != "success":
        errors.append("execution not successful")
    closure = check_closure(statement.roots, statement.assumptions,
                            trusted_assumptions)
    errors.extend(closure.errors)
    return ExecutionAssessment(not errors, tuple(errors), closure.reachable)
