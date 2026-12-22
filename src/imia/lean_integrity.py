"""Assess theorem-specific Lean axiom reports from a bound execution.

Reports are not authenticated here. Only use with trusted Lean execution evidence.
"""
from dataclasses import dataclass
import re
from .lean_runner import assess_lean_result

_NAME = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"


def audit_command(theorem_name: str) -> bytes:
    """Generate a command for a simple qualified Lean identifier."""
    if not re.fullmatch(_NAME, theorem_name):
        raise ValueError("unsupported theorem name")
    return ("\n#print axioms " + theorem_name + "\n").encode("ascii")


@dataclass(frozen=True)
class IntegrityAssessment:
    theorem_name: str
    axioms: tuple[str, ...]
    errors: tuple[str, ...]
    accepted: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_integrity(run, *, theorem, candidate, result, theorem_name,
                     allowed_axioms: frozenset[str]):
    """Check an exact run containing a final #print axioms command.

    The caller must establish that the named declaration is the intended
    theorem and that the output comes from the trusted Lean process.
    """
    command = audit_command(theorem_name)
    errors = list(assess_lean_result(run, theorem=theorem, candidate=candidate,
                                     result=result))
    if not candidate.endswith(command):
        errors.append("missing final audit command")
    prefix = "'" + theorem_name + "' "
    lines = [line for line in run.stdout.splitlines() if line.startswith(prefix)]
    axioms = ()
    if len(lines) != 1:
        errors.append("missing or ambiguous theorem audit")
    else:
        line = lines[0][len(prefix):]
        if line == "does not depend on any axioms":
            pass
        else:
            match = re.fullmatch(r"depends on axioms: \\[([^\\]]*)\\]", line)
            if not match:
                errors.append("unrecognized axiom report")
            else:
                names = tuple(s.strip() for s in match.group(1).split(","))
                if not names or any(not re.fullmatch(_NAME, s) for s in names):
                    errors.append("invalid axiom list")
                else:
                    axioms = names
                    if len(set(names)) != len(names):
                        errors.append("duplicate axiom")
                    if any(s not in allowed_axioms or s == "sorryAx" for s in names):
                        errors.append("prohibited axiom")
    return IntegrityAssessment(theorem_name, axioms, tuple(errors), not errors)
