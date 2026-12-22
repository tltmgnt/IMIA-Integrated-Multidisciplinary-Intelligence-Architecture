"""Replay a recorded Lean run and bind it to an independently reviewed name.

The caller must trust the executable and environment and supply a reviewed
name binding. This is not a sandbox or a mathematical proof checker.
"""
from dataclasses import dataclass
from .lean_runner import run_lean, assess_lean_result, digest
from .lean_integrity import assess_integrity


@dataclass(frozen=True)
class ReplayAssessment:
    accepted: bool
    errors: tuple[str, ...]
    proof_validity: str = "NOT_ASSESSED"


def assess_replay(run, *, theorem, candidate, result, theorem_name,
                  reviewed_binding, allowed_axioms, executable,
                  timeout_seconds=30):
    """Replay only after the caller's independent binding matches exact bytes.

    reviewed_binding is a tuple (theorem_name, theorem_sha256, candidate_sha256)
    supplied by a trusted reviewer, NOT extracted from the candidate.
    The executable and its environment must be independently trusted.
    """
    errors = list(assess_lean_result(run, theorem=theorem,
                                   candidate=candidate, result=result))
    if reviewed_binding != (theorem_name, digest(theorem), digest(candidate)):
        errors.append("reviewed theorem binding mismatch")
    if errors:
        return ReplayAssessment(False, tuple(errors))
    try:
        original = assess_integrity(run, theorem=theorem, candidate=candidate,
            result=result, theorem_name=theorem_name, allowed_axioms=allowed_axioms)
        if not original.accepted:
            return ReplayAssessment(False, original.errors)
        replay = run_lean(theorem, candidate, executable=executable,
                          timeout_seconds=timeout_seconds)
        if replay.result_bytes() != result:
            errors.append("independent replay mismatch")
        audit = assess_integrity(replay, theorem=theorem, candidate=candidate,
            result=replay.result_bytes(), theorem_name=theorem_name,
            allowed_axioms=allowed_axioms)
        errors.extend(audit.errors)
    except (OSError, ValueError) as exc:
        errors.append("replay unavailable or invalid: " + str(exc))
    return ReplayAssessment(not errors, tuple(errors))
