"""Extract Lean's reported transitive axioms; not a full declaration graph."""
import re
from .g6_attested_review import evaluate_g6_review
from .g6_candidate_execution import verify_candidate_record

_NAME = r"[A-Za-z_][A-Za-z0-9_'.]*"

def extract_axioms(record, theorem_name):
    """Read exactly one matching Lean report from stdout, never stderr.

    The runner/toolchain and source must be trusted. Output is not authenticated
    by parsing it; use the attested review gate as well.
    """
    check = verify_candidate_record(record)
    p = record["payload"]
    if not check["matches"] or p["status"] != "LEAN_ACCEPTED" or p.get("return_code") != 0:
        raise ValueError("invalid execution")
    if not isinstance(theorem_name, str) or not re.fullmatch(_NAME, theorem_name) or p.get("theorem_name") != theorem_name:
        raise ValueError("theorem identity mismatch")
    stdout = p["tool_output"]["stdout"]
    if not isinstance(stdout, str):
        raise ValueError("invalid stdout")
    prefix = "'" + theorem_name + "' "
    reports = [line.strip()[len(prefix):] for line in stdout.splitlines()
               if line.strip().startswith(prefix)]
    if len(reports) != 1:
        raise ValueError("missing or ambiguous theorem report")
    report = reports[0]
    if report == "does not depend on any axioms":
        return ()
    m = re.fullmatch(r"depends on axioms: \\[([^\\]]*)\\]", report)
    if not m:
        raise ValueError("malformed axiom report")
    names = tuple(s.strip() for s in m.group(1).split(","))
    if not all(re.fullmatch(_NAME, n) for n in names) or len(set(names)) != len(names):
        raise ValueError("invalid axiom names")
    return tuple(sorted(names))

def evaluate_extracted_review(original, replay, statement, attestation, **kwargs):
    """Require extracted axiom sets to match each other and declared roots.

    Does not infer intermediate dependency edges or establish proof validity.
    """
    result = evaluate_g6_review(original, replay, statement, attestation, **kwargs)
    errors = list(result["errors"])
    try:
        name = original["payload"]["theorem_name"]
        a = extract_axioms(original, name)
        b = extract_axioms(replay, name)
        if a != b:
            errors.append("extracted axiom mismatch")
        if len(set(statement.roots)) != len(statement.roots) or set(a) != set(statement.roots):
            errors.append("declared roots differ from extracted axioms")
    except (KeyError, TypeError, ValueError, AttributeError):
        errors.append("axiom extraction failed")
    return dict(result, eligible_for_review=not errors, errors=tuple(errors))
