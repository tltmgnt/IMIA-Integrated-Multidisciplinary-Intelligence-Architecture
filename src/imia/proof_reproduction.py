"""M46: reproduce a reviewed artifact and gate on reported axioms.

Environment independence and dependency necessity require external review.
"""
from hashlib import sha256
import json
import re
from pathlib import Path

from imia.lean_sublemma_runner import verify_sublemma


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def parse_axioms(line):
    """Parse the runner's single axiom report; reject unrecognized formats."""
    if not isinstance(line, str):
        raise ValueError("missing axiom report")
    if re.search(r"does not depend on any axioms\\s*$", line):
        return set()
    match = re.search(r"depends on axioms:\\s*\\[([^\\]]*)\\]\\s*$", line)
    if not match:
        raise ValueError("unrecognized axiom report")
    names = [x.strip() for x in match.group(1).split(",") if x.strip()]
    if not names or any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_'.]*", n) for n in names):
        raise ValueError("invalid axiom names")
    return set(names)


def reproduce(*, source_path, project_dir, reviewed_specification,
              original_source_sha256, allowed_axioms, environment_manifest,
              timeout_seconds=120):
    """Re-run the exact reviewed artifact in a separately prepared environment.

    The caller must arrange isolation and authenticate the environment manifest.
    This function does not establish that the environment is independent.
    """
    if not isinstance(original_source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", original_source_sha256):
        raise ValueError("original source digest required")
    if not isinstance(allowed_axioms, (list, tuple)) or any(
        not isinstance(a, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_'.]*", a)
        for a in allowed_axioms
    ):
        raise ValueError("explicit axiom allowlist required")
    if not isinstance(environment_manifest, dict) or any(
        not isinstance(environment_manifest.get(k), str) or not environment_manifest[k].strip()
        for k in ("environment_id", "lean_version", "dependency_lock_sha256", "operator")
    ):
        raise ValueError("environment manifest incomplete")
    if not re.fullmatch(r"[0-9a-f]{64}", environment_manifest["dependency_lock_sha256"]):
        raise ValueError("dependency lock digest required")
    if not isinstance(reviewed_specification, dict) or reviewed_specification.get("source_sha256") != original_source_sha256:
        raise ValueError("reviewed specification does not match original artifact")
    if sha256(Path(source_path).read_bytes()).hexdigest() != original_source_sha256:
        raise ValueError("source differs from original artifact")
    result = verify_sublemma(source_path, project_dir=project_dir,
                             approved_specification=reviewed_specification,
                             timeout_seconds=timeout_seconds)
    reasons = []
    if result.get("status") != "LEAN_ACCEPTED" or result.get("source_sha256") != original_source_sha256:
        reasons.append("artifact not accepted with matching digest")
    try:
        axioms = parse_axioms(result.get("axiom_report_line"))
    except ValueError:
        axioms = set()
        reasons.append("missing or unrecognized axiom report")
    if "sorryAx" in axioms:
        reasons.append("incomplete proof")
    if axioms - set(allowed_axioms):
        reasons.append("unauthorized axioms")
    payload = {"schema": "imia.proof-reproduction/1.0",
               "source_sha256": original_source_sha256,
               "environment_manifest": environment_manifest,
               "allowed_axioms": sorted(set(allowed_axioms)),
               "reported_axioms": sorted(axioms), "execution": result,
               "gate": "REVIEW_REQUIRED" if not reasons else "BLOCKED",
               "blocking_reasons": reasons,
               "independence_verified": False, "dependency_necessity_verified": False,
               "claim_promoted": False, "human_review_required": True}
    payload["reproduction_sha256"] = _hash(payload)
    return payload
