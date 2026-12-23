"""Milestone 42: bounded tactic search and feedback classification.

Search candidates are a fixed, auditable tactic portfolio. Lean execution is
permitted only when a reviewer-approved manifest binds the exact generated
source bytes to the reviewed proposition. This is not open-ended theorem proving.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from typing import Any, Mapping, Sequence

from imia.formal_proof_construction import build_lean_source, construct_and_verify_candidate

SCHEMA = "imia.autonomous-proof-search/1.0"
_TACTICS = (
    ("simp", "by simp"),
    ("aesop", "by aesop"),
    ("omega", "by omega"),
    ("norm_num", "by norm_num"),
    ("ring", "by ring"),
    ("positivity", "by positivity"),
    ("decide", "by decide"),
)
_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def generate_tactic_candidates(*, theorem_name: str, proposition: str,
                                imports: Sequence[str] = ("Mathlib",),
                                allowed_tactics: Sequence[str] | None = None,
                                max_candidates: int = 7) -> list[dict[str, Any]]:
    """Generate deterministic proof-attempt sources from a fixed tactic portfolio."""
    if type(max_candidates) is not int or not 1 <= max_candidates <= len(_TACTICS):
        raise ValueError(f"max_candidates must be between 1 and {len(_TACTICS)}")
    allowed = set(allowed_tactics) if allowed_tactics is not None else {name for name, _ in _TACTICS}
    known = {name for name, _ in _TACTICS}
    if not allowed or not allowed.issubset(known):
        raise ValueError("allowed_tactics must be a nonempty subset of the built-in tactic portfolio")
    rows = []
    for name, proof in _TACTICS:
        if name not in allowed:
            continue
        source = build_lean_source(theorem_name=theorem_name, proposition=proposition,
                                   proof_term=proof, imports=imports)
        rows.append({
            "strategy_id": name,
            "proof_term": proof,
            "source": source,
            "source_sha256": _sha(source.encode("utf-8")),
            "search_order": len(rows),
        })
        if len(rows) >= max_candidates:
            break
    return rows


def classify_lean_feedback(execution: Mapping[str, Any]) -> dict[str, str]:
    """Map runner outcomes and compiler diagnostics to stable repair categories."""
    status = execution.get("status")
    output = " ".join(str(execution.get(key, "")) for key in ("stdout", "stderr")).lower()
    if status == "LEAN_ACCEPTED":
        category, action = "PROOF_TERM_ACCEPTED", "submit_exact_artifact_for_independent_review"
    elif status == "TIMEOUT":
        category, action = "SEARCH_TIMEOUT", "reduce_search_scope_or_increase_reviewed_timeout"
    elif status in {"TOOLCHAIN_UNAVAILABLE", "EXECUTION_ERROR"}:
        category, action = "RUNNER_UNAVAILABLE", "repair_toolchain_before_retry"
    elif "unknown identifier" in output or "unknown constant" in output:
        category, action = "MISSING_IDENTIFIER_OR_IMPORT", "inspect_namespaces_and_reviewed_imports"
    elif "type mismatch" in output or "application type mismatch" in output:
        category, action = "TYPE_MISMATCH", "revise_formalization_or_tactic"
    elif "unsolved goals" in output or "no goals to be solved" in output:
        category, action = "GOAL_STATE_MISMATCH", "inspect_goal_state_and_tactic_sequence"
    elif status == "LEAN_REJECTED":
        category, action = "TACTIC_OR_PROPOSITION_REJECTED", "generate_a_distinct_reviewed_attempt"
    else:
        category, action = "INDETERMINATE", "human_diagnosis_required"
    return {"category": category, "recommended_action": action}


def run_bounded_proof_search(
    *,
    candidate: Mapping[str, Any],
    theorem_name: str,
    lean_proposition: str,
    project_dir: str,
    reviewed_specifications: Mapping[str, Mapping[str, Any]],
    imports: Sequence[str] = ("Mathlib",),
    allowed_tactics: Sequence[str] | None = None,
    max_attempts: int = 7,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """Run only exact tactic attempts whose source has a matching reviewed manifest.

    reviewed_specifications is keyed by tactic strategy ID. Each manifest must
    bind its own exact source_path, source_sha256, theorem name, proposition,
    reviewer, and attestation using the existing reviewed-spec schema.
    """
    if not isinstance(candidate, Mapping):
        raise ValueError("candidate must be a mapping")
    for key in ("candidate_id", "problem_id", "statement", "proof_strategy"):
        if not isinstance(candidate.get(key), str) or not candidate[key].strip():
            raise ValueError(f"candidate.{key} is required")
    if not isinstance(reviewed_specifications, Mapping):
        raise ValueError("reviewed_specifications must be a mapping")
    attempts = generate_tactic_candidates(
        theorem_name=theorem_name, proposition=lean_proposition,
        imports=imports, allowed_tactics=allowed_tactics,
        max_candidates=max_attempts,
    )
    results = []
    for attempt in attempts:
        strategy = attempt["strategy_id"]
        spec = reviewed_specifications.get(strategy)
        if not isinstance(spec, Mapping):
            results.append({
                "strategy_id": strategy, "status": "AWAITING_REVIEW",
                "source_sha256": attempt["source_sha256"],
                "classification": {"category": "REVIEW_MANIFEST_MISSING",
                                   "recommended_action": "review_exact_source_and_provide_manifest"},
            })
            continue
        try:
            from pathlib import Path
            relative = Path(f"IMIA/search_{_sha(candidate['candidate_id'].encode())[:10]}_{strategy}.lean")
            if spec.get("source_path") != relative.as_posix():
                raise ValueError("reviewed specification source_path does not match deterministic attempt path")
            if spec.get("source_sha256") != attempt["source_sha256"]:
                raise ValueError("reviewed specification source_sha256 does not match generated attempt")
            result = construct_and_verify_candidate(
                candidate=candidate, theorem_name=theorem_name,
                lean_proposition=lean_proposition, proof_term=attempt["proof_term"],
                reviewed_specification=spec, project_dir=project_dir,
                artifact_relative_path=relative.as_posix(), imports=imports,
                timeout_seconds=timeout_seconds,
            )
            execution = result["execution"]
            feedback = classify_lean_feedback(execution)
            results.append({
                "strategy_id": strategy,
                "status": execution.get("status", "INDETERMINATE"),
                "source_sha256": attempt["source_sha256"],
                "evidence_sha256": result["evidence_sha256"],
                "classification": feedback,
                "execution": execution,
            })
        except (ValueError, FileExistsError, OSError) as exc:
            results.append({
                "strategy_id": strategy, "status": "ATTEMPT_SETUP_REJECTED",
                "source_sha256": attempt["source_sha256"],
                "classification": {"category": "REVIEW_OR_ARTIFACT_BINDING_FAILURE",
                                   "recommended_action": "correct_manifest_or_artifact_collision"},
                "error": str(exc),
            })
    accepted = [row for row in results if row["status"] == "LEAN_ACCEPTED"]
    payload = {
        "schema": SCHEMA,
        "candidate_id": candidate["candidate_id"],
        "problem_id": candidate["problem_id"],
        "theorem_name": theorem_name,
        "proposition_sha256": _sha(lean_proposition.encode("utf-8")),
        "attempt_limit": max_attempts,
        "attempt_count": len(results),
        "attempts": results,
        "selected_attempt": accepted[0]["strategy_id"] if accepted else None,
        "search_outcome": "CANDIDATE_ACCEPTED_BY_LEAN" if accepted else
                          ("REVIEW_REQUIRED" if any(x["status"] == "AWAITING_REVIEW" for x in results)
                           else "NO_ACCEPTED_CANDIDATE"),
        "governance": {
            "search_is_bounded": True,
            "tactic_portfolio_is_fixed": True,
            "proof_term_invented_by_this_module": False,
            "lean_execution_sandboxed": False,
            "independent_reproduction_completed": False,
            "candidate_semantic_equivalence_proven": False,
            "claim_promoted": False,
            "millennium_problem_solved": False,
            "human_review_required": True,
        },
    }
    payload["search_evidence_sha256"] = _sha(_canonical(payload))
    return payload
