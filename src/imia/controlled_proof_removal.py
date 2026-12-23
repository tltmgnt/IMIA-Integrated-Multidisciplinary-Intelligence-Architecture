"""M52: execute reviewed, statement-aligned Lean proof-removal variants.

Each variant is a separately reviewed Lean source artifact. This module checks
that its manifest declares the same theorem identifier and proposition as the
baseline, then runs the existing reviewed Lean verifier. It does NOT prove
elaborated-type equivalence, isolated semantic removal, logical necessity, or
independent reproduction. Only trusted reviewed source may be executed.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from collections.abc import Mapping
from typing import Any

from imia.lean_sublemma_runner import _manifest, verify_sublemma


def _digest(value: Any) -> str:
    return sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _job_spec(job: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(job, Mapping):
        raise ValueError("each execution job must be a mapping")
    required = ("source_path", "project_dir", "approved_specification")
    if any(key not in job for key in required):
        raise ValueError("job requires source_path, project_dir, and approved_specification")
    return _manifest(job["approved_specification"])


def _execute(job: Mapping[str, Any], timeout_seconds: int) -> dict[str, Any]:
    try:
        result = verify_sublemma(
            job["source_path"],
            project_dir=job["project_dir"],
            approved_specification=job["approved_specification"],
            timeout_seconds=timeout_seconds,
        )
    except TimeoutError as exc:
        return {"status": "TIMEOUT", "error": str(exc)}
    except (ValueError, OSError, TypeError, KeyError) as exc:
        return {"status": "BLOCKED_INVALID_INPUT", "error": str(exc)}
    status = result.get("status")
    if status == "LEAN_ACCEPTED":
        label = "LEAN_ACCEPTED_REVIEW_REQUIRED"
    elif status == "LEAN_REJECTED":
        label = "LEAN_REJECTED"
    elif status == "TIMEOUT":
        label = "TIMEOUT"
    else:
        label = "INCONCLUSIVE_UNRECOGNIZED_RESULT"
    return {"status": label, "execution": result}


def run_controlled_proof_removal(
    *,
    baseline: Mapping[str, Any],
    variants: Mapping[str, Mapping[str, Any]],
    environment_manifest: Mapping[str, Any],
    timeout_seconds: int = 120,
    max_experiments: int = 10,
) -> dict[str, Any]:
    """Run one baseline and up to max_experiments reviewed variants.

    A variant key is the reviewer-declared lemma targeted for removal. Every
    job has its own source and reviewed specification. Exact manifest
    proposition and theorem-name equality is checked before any subprocess
    execution. This is declaration-level alignment, not semantic equivalence.
    """
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 600:
        raise ValueError("timeout_seconds must be 1..600")
    if type(max_experiments) is not int or not 1 <= max_experiments <= 100:
        raise ValueError("max_experiments must be 1..100")
    if not isinstance(variants, Mapping) or len(variants) > max_experiments:
        raise ValueError("variants must fit the declared experiment budget")
    if not isinstance(environment_manifest, Mapping):
        raise ValueError("environment_manifest required")
    env = dict(environment_manifest)
    for key in ("environment_id", "lean_version", "dependency_lock_sha256", "operator"):
        if not isinstance(env.get(key), str) or not env[key].strip():
            raise ValueError(f"environment_manifest.{key} is required")
    if not re.fullmatch(r"[0-9a-f]{64}", env["dependency_lock_sha256"]):
        raise ValueError("dependency_lock_sha256 must be lowercase SHA-256")

    base_spec = _job_spec(baseline)
    root = base_spec["theorem_name"]
    proposition = base_spec["proposition"]
    prepared = []
    for lemma, job in sorted(variants.items()):
        if not isinstance(lemma, str) or not lemma.strip() or lemma == root:
            raise ValueError("each variant must name a non-root target lemma")
        spec = _job_spec(job)
        if spec["theorem_name"] != root or spec["proposition"] != proposition:
            raise ValueError("variant theorem identifier and declared proposition must match baseline")
        prepared.append((lemma, job, spec))

    baseline_result = _execute(baseline, timeout_seconds)
    rows = []
    for lemma, job, spec in prepared:
        outcome = _execute(job, timeout_seconds)
        rows.append({
            "target_lemma": lemma,
            "source_path": spec["source_path"],
            "source_sha256": spec["source_sha256"],
            "status": outcome["status"],
            "outcome": outcome,
            "statement_alignment": "DECLARED_PROPOSITION_AND_NAME_MATCH",
            "semantic_removal_verified": False,
        })

    payload = {
        "schema": "imia.controlled-proof-removal/1.0",
        "theorem_name": root,
        "declared_proposition": proposition,
        "baseline_source_path": base_spec["source_path"],
        "baseline_source_sha256": base_spec["source_sha256"],
        "baseline": baseline_result,
        "environment_manifest": env,
        "environment_manifest_sha256": _digest(env),
        "experiments": rows,
        "experiment_count": len(rows),
        "untested_or_unsubmitted": [],
        "logical_necessity_proven": False,
        "elaborated_statement_equivalence_verified": False,
        "semantic_removal_verified": False,
        "independent_reproduction_verified": False,
        "claim_promoted": False,
        "human_review_required": True,
        "limitations": [
            "The proposition match is manifest-declared; elaborated Lean types are not compared.",
            "The target lemma's semantic removal is not independently verified.",
            "A failed variant may reflect syntax, dependencies, environment, or proof failure.",
            "Hashes detect content changes but do not authenticate reviewers or execution.",
            "Lean subprocess execution is not sandboxed; execute only trusted reviewed source.",
        ],
    }
    payload["evidence_sha256"] = _digest(payload)
    return payload
