"""Compare declared statement structure, not mathematical equivalence."""
from dataclasses import dataclass


@dataclass(frozen=True)
class StatementStructure:
    statement: str
    definitions: tuple[str, ...]
    quantifiers: tuple[str, ...]
    assumptions: tuple[str, ...]


@dataclass(frozen=True)
class StatementCorrespondence:
    obligation_id: str
    discrepancies: tuple[str, ...]
    semantic_status: str = "REVIEW_REQUIRED"
    proof_validity: str = "NOT_ASSESSED"


def compare_statements(obligation_id: str, original: StatementStructure,
                       formal: StatementStructure) -> StatementCorrespondence:
    """Report literal differences; neither equality nor difference proves equivalence.

    The caller must supply independently reviewed representations. In particular,
    natural-language and formal syntax normally differ even for equivalent claims.
    """
    if not obligation_id.strip():
        raise ValueError("missing obligation identity")
    differences = []
    for field in ("statement", "definitions", "quantifiers", "assumptions"):
        a, b = getattr(original, field), getattr(formal, field)
        if field == "statement" and (not a.strip() or not b.strip()):
            differences.append("missing statement")
        if a != b:
            differences.append("different " + field)
    return StatementCorrespondence(obligation_id, tuple(differences))
