"""Milestone 35: execute and compare queued proof revalidation in two environments.

This orchestrator runs only caller-reviewed Lean artifacts through the existing
reviewed-specification runner. It emits non-promoting evidence for human review.
"""
from __future__ import annotations
from hashlib import sha256
import json
import re
from pathlib import Path
from typing import Any, Mapping

from imia.lean_sublemma_runner import verify_sublemma
from imia.independent_reproduction import compare_independent_runs, register_independent_reproduction
from imia.proof_registry import ProofRegistry
from imia.theorem_assurance import classify_axiom_policy

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_'.]*")
_SHA = re.compile(r"[0-9a-f]{64}")

def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()

def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()

def _axioms(line: Any, theorem_name: str) -> tuple[str, ...]:
    if not isinstance(line, str):
        raise ValueError("Lean axiom report missing")
    prefix = "'" + theorem_name + "' "
    if not line.startswith(prefix):
        raise ValueError("Lean axiom report theorem identity mismatch")
    report = line[len(prefix):]
    if report == "does not depend on any axioms":
        return ()
    match = re.fullmatch(r"depends on axioms: \[([^\]]*)\]", report)
    if not match:
        raise ValueError("malformed Lean axiom report")
    names = tuple(part.strip() for part in match.group(1).split(","))
    if not names or any(not _NAME.fullmatch(name) for name in names) or len(set(names)) != len(names):
        raise ValueError("invalid Lean axiom names")
    return tuple(sorted(names))

def _validate_environment(environment: Mapping[str, Any], label: str) -> dict[str, Any]:
    if not isinstance(environment, Mapping):
        raise ValueError(f"{label} environment must be a mapping")
    required = ("environment_id", "project_dir", "source_path", "lean_version",
                "project_commit", "dependencies")
    if any(key not in environment for key in required):
        raise ValueError(f"{label} environment missing required identity fields")
    for key in ("environment_id", "lean_version", "project_commit"):
        if not isinstance(environment[key], str) or not environment[key].strip():
            raise ValueError(f"{label}.{key} must be non-empty")
    if not isinstance(environment["dependencies"], list):
        raise ValueError(f"{label}.dependencies must be a list")
    for item in environment["dependencies"]:
        if not isinstance(item, Mapping) or not isinstance(item.get("path"), str) or not _SHA.fullmatch(str(item.get("sha256", ""))):
            raise ValueError(f"{label} dependency entries require path and SHA-256")
    project = Path(environment["project_dir"]).resolve(strict=True)
    source = Path(environment["source_path"]).resolve(strict=True)
    if not source.is_relative_to(project):
        raise ValueError(f"{label} source must be inside project directory")
    return {**dict(environment), "_project": project, "_source": source}

def execute_proof_revalidation(
    task: Mapping[str, Any],
    reviewed_specification: Mapping[str, Any] | str | Path,
    primary_environment: Mapping[str, Any],
    independent_environment: Mapping[str, Any],
    *,
    timeout_seconds: int = 120,
    registry: ProofRegistry | None = None,
    reproduction_evidence_id: str | None = None,
    reviewed_axioms: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Run reviewed source twice; return evidence and never complete/promote the task."""
    if not isinstance(task, Mapping) or task.get("state") != "REVALIDATION_IN_PROGRESS":
        raise ValueError("task must already be REVALIDATION_IN_PROGRESS")
    if not isinstance(task.get("queue_id"), str) or not task["queue_id"].strip():
        raise ValueError("task queue_id is required")
    primary = _validate_environment(primary_environment, "primary")
    independent = _validate_environment(independent_environment, "independent")
    if primary["environment_id"] == independent["environment_id"]:
        raise ValueError("independent environments must have distinct IDs")
    if primary["_project"] == independent["_project"]:
        raise ValueError("independent environments must use distinct project directories")
    if primary["_source"].read_bytes() != independent["_source"].read_bytes():
        raise ValueError("source artifacts differ before execution")
    spec = reviewed_specification
    if isinstance(spec, Mapping):
        spec = dict(spec)
    expected_hash = spec.get("source_sha256") if isinstance(spec, Mapping) else None
    if expected_hash and sha256(primary["_source"].read_bytes()).hexdigest() != expected_hash:
        raise ValueError("source does not match reviewed specification")

    executions = []
    for env in (primary, independent):
        result = verify_sublemma(env["_source"], project_dir=env["_project"],
                                 approved_specification=spec, timeout_seconds=timeout_seconds)
        executions.append(result)
    source_hashes = [r.get("source_sha256") for r in executions]
    theorem_name = executions[0].get("theorem_name")
    errors = []
    if source_hashes[0] != source_hashes[1] or source_hashes[0] != sha256(primary["_source"].read_bytes()).hexdigest():
        errors.append("source identity mismatch")
    if any(r.get("status") != "LEAN_ACCEPTED" or r.get("return_code") != 0 for r in executions):
        errors.append("one or more Lean executions did not pass")
    axiom_sets: list[tuple[str, ...]] = []
    for result in executions:
        try:
            axiom_sets.append(_axioms(result.get("axiom_report_line"), result.get("theorem_name", "")))
        except ValueError as exc:
            errors.append(str(exc))
            axiom_sets.append(())
    if axiom_sets[0] != axiom_sets[1]:
        errors.append("transitive axiom sets disagree")
    policies = []
    for result, axioms in zip(executions, axiom_sets):
        audit = {"status": "AXIOM_AUDIT_COMPLETE" if result.get("status") == "LEAN_ACCEPTED" and result.get("return_code") == 0 and result.get("axiom_report_line") else "AXIOM_AUDIT_UNPARSED",
                 "axiom_set_complete": bool(result.get("axiom_report_line")),
                 "axioms": list(axioms),
                 "audit_sha256": _digest({"source_sha256": result.get("source_sha256"), "axioms": list(axioms), "report": result.get("axiom_report_line")})}
        policy = classify_axiom_policy(audit, reviewed_allowlist=reviewed_axioms)
        policies.append(policy)
        if policy["status"] != "AXIOMS_WITHIN_REVIEWED_ALLOWLIST":
            errors.append("axiom policy is not within reviewed allowlist")

    summaries = []
    for env, result in zip((primary, independent), executions):
        summaries.append({
            "source_sha256": result.get("source_sha256"),
            "dependencies": list(env["dependencies"]),
            "toolchain_inventory": {"lean": {"version": env["lean_version"]}},
            "execution": {
                "formal_check_status": "FORMAL_CHECK_PASSED" if result.get("status") == "LEAN_ACCEPTED" and result.get("return_code") == 0 else "FORMAL_CHECK_FAILED",
                "repository_commit": env["project_commit"],
            },
        })
    comparison = compare_independent_runs(
        summaries[0], summaries[1],
        primary_environment_id=primary["environment_id"],
        independent_environment_id=independent["environment_id"])
    if axiom_sets[0] != axiom_sets[1]:
        comparison["status"] = "AXIOM_SET_DISAGREEMENT"
    comparison["axiom_sets"] = [list(x) for x in axiom_sets]
    comparison["axiom_sets_match"] = axiom_sets[0] == axiom_sets[1]
    comparison["execution_errors"] = sorted(set(errors))
    comparison["comparison_sha256"] = _digest({k: v for k, v in comparison.items() if k != "comparison_sha256"})

    if errors and comparison["status"] == "INDEPENDENT_REPRODUCTION_MATCH":
        comparison["status"] = "REPRODUCTION_INCOMPLETE"
        comparison["comparison_sha256"] = _digest({k: v for k, v in comparison.items() if k != "comparison_sha256"})
    record = {
        "schema": "imia.proof-revalidation-execution/1.0",
        "queue_id": task["queue_id"],
        "event_id": task.get("event_id"),
        "impact_analysis_sha256": task.get("impact_analysis_sha256"),
        "theorem_name": theorem_name,
        "source_sha256": source_hashes[0] if source_hashes[0] == source_hashes[1] else None,
        "primary_execution": executions[0],
        "independent_execution": executions[1],
        "independent_comparison": comparison,
        "axiom_audit": {"primary": list(axiom_sets[0]), "independent": list(axiom_sets[1]),
                        "match": axiom_sets[0] == axiom_sets[1],
                        "policy_decision": [p["status"] for p in policies], "policy_evidence": policies},
        "review": {"required": True, "claim_promoted": False,
                   "proof_validity": "NOT_ASSESSED"},
    }
    record["evidence_sha256"] = _digest(record)
    updated_registry = None
    if registry is not None:
        if not reproduction_evidence_id:
            raise ValueError("reproduction_evidence_id required when registry is supplied")
        updated_registry = register_independent_reproduction(
            registry, evidence_id=reproduction_evidence_id, comparison=comparison)
    return {"status": "READY_FOR_REVIEW" if not errors and comparison["status"] == "INDEPENDENT_REPRODUCTION_MATCH" else "REVALIDATION_BLOCKED",
            "evidence": record, "evidence_sha256": record["evidence_sha256"],
            "recommended_lifecycle_outcome": "REVALIDATED" if not errors and comparison["status"] == "INDEPENDENT_REPRODUCTION_MATCH" else "INDETERMINATE",
            "registry": updated_registry, "claim_promoted": False}
