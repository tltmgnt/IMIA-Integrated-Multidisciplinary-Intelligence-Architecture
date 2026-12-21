"""Bridge Millennium workspaces to the structural proof-dependency auditor."""
from __future__ import annotations
from typing import Any
from .proof_dependency_auditor import audit_proof_dependencies

_STATUS = {"OPEN": "OPEN", "IN_PROGRESS": "IN_REVIEW", "BLOCKED": "OPEN",
           "DISCHARGED_PROPOSED": "IN_REVIEW", "REJECTED": "REJECTED"}

def workspace_obligation_manifest(workspace: dict[str, Any]) -> dict[str, Any]:
    """Build an explicit dependency manifest; roots require researcher mapping.

    Set workspace["target_obligation_ids"] to the obligation IDs that directly
    represent the target claim. Each obligation may include depends_on, claim_id,
    and assumptions. Missing roots remain visible as TARGET_CLAIM_UNMAPPED.
    """
    problem = workspace.get("problem", {})
    problem_id = problem.get("id")
    if not isinstance(problem_id, str) or not problem_id:
        raise ValueError("workspace problem.id is required")
    target = f"millennium:{problem_id}:target"
    raw = workspace.get("obligations")
    if not isinstance(raw, list) or not raw:
        raise ValueError("workspace obligations must be a nonempty list")
    roots = workspace.get("target_obligation_ids", [])
    if not isinstance(roots, list) or any(not isinstance(x, str) for x in roots):
        raise ValueError("target_obligation_ids must be a list of obligation IDs")
    ids = {item.get("id") for item in raw if isinstance(item, dict)}
    unknown_roots = sorted(set(roots) - ids)
    if unknown_roots:
        raise ValueError("unknown target obligation IDs: " + ", ".join(unknown_roots))
    obligations = []
    for item in raw:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError("each workspace obligation must have a string id")
        oid = item["id"]
        deps = item.get("depends_on", [])
        assumptions = item.get("assumptions", [])
        claim_id = target if oid in roots else item.get("claim_id", oid)
        obligations.append({
            "id": oid, "claim_id": claim_id, "depends_on": deps,
            "status": _STATUS.get(item.get("status"), "OPEN"),
            "assumptions": assumptions,
        })
    return {"schema": "imia.proof-obligations.v1",
            "target_claim_id": target, "obligations": obligations}

def audit_millennium_workspace(workspace: dict[str, Any]) -> dict[str, Any]:
    """Audit one workspace without modifying it or certifying its claims."""
    report = audit_proof_dependencies(workspace_obligation_manifest(workspace))
    report["problem_id"] = workspace["problem"]["id"]
    report["workspace_schema"] = workspace.get("schema")
    report["solution_claim"] = False
    report["proof_complete"] = False
    report["claim_promoted"] = False
    report["proof_registry_mutated"] = False
    report["limitations"] = list(report["limitations"]) + [
        "Workspace DISCHARGED_PROPOSED is mapped to IN_REVIEW, never VERIFIED.",
        "Target obligation roots must be explicitly mapped by a researcher.",
        "This adapter does not infer mathematical dependencies from prose.",
    ]
    return report

def audit_all_millennium_workspaces(directory="research/millennium") -> list[dict[str, Any]]:
    """Audit all six initialized workspaces; report missing files explicitly."""
    from pathlib import Path
    from .millennium import list_problems
    from .millennium_workspace import load_workspace
    root = Path(directory)
    reports = []
    for problem in list_problems():
        path = root / f"{problem.id}.json"
        if not path.exists():
            reports.append({"problem_id": problem.id, "status": "WORKSPACE_NOT_INITIALIZED",
                            "solution_claim": False, "proof_complete": False})
            continue
        reports.append(audit_millennium_workspace(load_workspace(path)))
    return reports
