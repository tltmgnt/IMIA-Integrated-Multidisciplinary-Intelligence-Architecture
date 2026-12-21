"""Persistent, non-certifying workspaces for the six Millennium research tracks.

The workspace records researcher-authored obligations and evidence references.
It never infers proof validity or promotes a mathematical claim automatically.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .millennium import get_problem, list_problems

WORKSPACE_SCHEMA = "imia.millennium.workspace.v1"
OBLIGATION_STATES = {"OPEN", "IN_PROGRESS", "BLOCKED", "DISCHARGED_PROPOSED", "REJECTED"}
FORMAL_STATES = {"NOT_RUN", "PASSED", "FAILED", "INCONCLUSIVE"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def new_workspace(problem_id: str) -> dict[str, Any]:
    """Create a workspace with explicitly incomplete starter obligations."""
    problem = get_problem(problem_id)
    obligations = []
    for index, statement in enumerate(problem.core_obligations, start=1):
        obligations.append({
            "id": f"{problem.id}-starter-{index:02d}",
            "statement": statement,
            "kind": "starter_scaffold",
            "status": "OPEN",
            "required": True,
            "evidence_ids": [],
            "formal_check_ids": [],
            "notes": "Researcher-authored starter scaffold; not an exhaustive proof decomposition.",
            "updated_at": _now(),
        })
    return {
        "schema": WORKSPACE_SCHEMA,
        "problem": problem.to_dict(),
        "created_at": _now(),
        "updated_at": _now(),
        "claim_state": "PROPOSED",
        "solution_claim": False,
        "obligation_decomposition": "INCOMPLETE_STARTER_SCAFFOLD",
        "obligations": obligations,
        "hypotheses": [],
        "evidence": [],
        "formal_checks": [],
        "research_notes": [],
        "governance": {
            "automatic_claim_promotion": False,
            "formal_check_is_sufficient_for_solution": False,
            "human_review_required": True,
        },
    }


def validate_workspace(workspace: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if workspace.get("schema") != WORKSPACE_SCHEMA:
        errors.append("unsupported or missing workspace schema")
    problem_id = workspace.get("problem", {}).get("id")
    try:
        get_problem(problem_id)
    except (KeyError, TypeError):
        errors.append("workspace references an unknown problem")
    if workspace.get("solution_claim") is not False:
        errors.append("solution_claim must remain false in the research orchestrator")
    if workspace.get("claim_state") not in {"PROPOSED", "UNDER REVIEW", "SUPPORTED", "REPRODUCED", "REJECTED", "INCONCLUSIVE", "FURTHER TESTING"}:
        errors.append("invalid claim_state")
    ids: set[str] = set()
    for obligation in workspace.get("obligations", []):
        oid = obligation.get("id")
        if not oid or oid in ids:
            errors.append(f"missing or duplicate obligation id: {oid!r}")
        ids.add(oid)
        if obligation.get("status") not in OBLIGATION_STATES:
            errors.append(f"invalid obligation status for {oid}")
    return errors


def load_workspace(path: str | Path) -> dict[str, Any]:
    workspace = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = validate_workspace(workspace)
    if errors:
        raise ValueError("invalid workspace: " + "; ".join(errors))
    return workspace


def save_workspace(workspace: dict[str, Any], path: str | Path) -> None:
    errors = validate_workspace(workspace)
    if errors:
        raise ValueError("invalid workspace: " + "; ".join(errors))
    workspace["updated_at"] = _now()
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(workspace, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def initialize_workspace(problem_id: str, directory: str | Path = "research/millennium") -> Path:
    workspace = new_workspace(problem_id)
    path = Path(directory) / f"{problem_id}.json"
    if path.exists():
        raise FileExistsError(f"workspace already exists: {path}")
    save_workspace(workspace, path)
    return path


def add_obligation(
    workspace: dict[str, Any],
    statement: str,
    *,
    kind: str = "researcher_defined",
    required: bool = True,
) -> str:
    if not statement.strip():
        raise ValueError("obligation statement must not be empty")
    if not kind.strip():
        raise ValueError("obligation kind must not be empty")
    base = f"{workspace['problem']['id']}-{_slug(statement)[:48] or 'obligation'}"
    existing = {item["id"] for item in workspace["obligations"]}
    oid, suffix = base, 2
    while oid in existing:
        oid = f"{base}-{suffix}"
        suffix += 1
    workspace["obligations"].append({
        "id": oid, "statement": statement, "kind": kind, "status": "OPEN",
        "required": bool(required), "evidence_ids": [], "formal_check_ids": [],
        "notes": "", "updated_at": _now(),
    })
    return oid


def update_obligation(
    workspace: dict[str, Any],
    obligation_id: str,
    status: str,
    *,
    notes: str | None = None,
) -> None:
    if status not in OBLIGATION_STATES:
        raise ValueError(f"invalid obligation status: {status}")
    for item in workspace["obligations"]:
        if item["id"] == obligation_id:
            item["status"] = status
            if notes is not None:
                item["notes"] = notes
            item["updated_at"] = _now()
            return
    raise KeyError(f"unknown obligation: {obligation_id}")


def attach_evidence(workspace: dict[str, Any], obligation_id: str, evidence_id: str) -> None:
    if not evidence_id.strip():
        raise ValueError("evidence_id must not be empty")
    for item in workspace["obligations"]:
        if item["id"] == obligation_id:
            if evidence_id not in item["evidence_ids"]:
                item["evidence_ids"].append(evidence_id)
            return
    raise KeyError(f"unknown obligation: {obligation_id}")


def attach_formal_check(
    workspace: dict[str, Any], obligation_id: str, formal_check_id: str, status: str
) -> None:
    if status not in FORMAL_STATES:
        raise ValueError(f"invalid formal-check status: {status}")
    if not formal_check_id.strip():
        raise ValueError("formal_check_id must not be empty")
    for item in workspace["obligations"]:
        if item["id"] == obligation_id:
            if formal_check_id not in item["formal_check_ids"]:
                item["formal_check_ids"].append(formal_check_id)
            workspace["formal_checks"].append({
                "id": formal_check_id, "obligation_id": obligation_id,
                "status": status, "recorded_at": _now(),
            })
            return
    raise KeyError(f"unknown obligation: {obligation_id}")


def dashboard(workspace: dict[str, Any]) -> dict[str, Any]:
    """Return deterministic counts; timestamps and prose are intentionally omitted."""
    errors = validate_workspace(workspace)
    if errors:
        raise ValueError("invalid workspace: " + "; ".join(errors))
    obligations = workspace["obligations"]
    by_status = {state: sum(item["status"] == state for item in obligations) for state in sorted(OBLIGATION_STATES)}
    return {
        "problem_id": workspace["problem"]["id"],
        "title": workspace["problem"]["title"],
        "obligations_total": len(obligations),
        "obligations_by_status": by_status,
        "required_open_or_active": sum(
            item["required"] and item["status"] in {"OPEN", "IN_PROGRESS", "BLOCKED"}
            for item in obligations
        ),
        "evidence_links": sum(len(item["evidence_ids"]) for item in obligations),
        "formal_check_links": sum(len(item["formal_check_ids"]) for item in obligations),
        "formal_checks_by_status": {
            state: sum(item["status"] == state for item in workspace["formal_checks"])
            for state in sorted(FORMAL_STATES)
        },
        "claim_state": workspace["claim_state"],
        "solution_claim": False,
        "decomposition": workspace["obligation_decomposition"],
        "limitations": [
            "Obligation coverage is researcher-defined and may be incomplete.",
            "A formal-check pass verifies only its encoded artifact under its declared kernel, axioms, and dependencies.",
            "No dashboard count establishes a Millennium Prize solution.",
        ],
    }


def all_dashboards(directory: str | Path = "research/millennium") -> list[dict[str, Any]]:
    root = Path(directory)
    reports = []
    for problem in list_problems():
        path = root / f"{problem.id}.json"
        reports.append(dashboard(load_workspace(path)) if path.exists() else {
            "problem_id": problem.id, "title": problem.title, "workspace": "NOT_INITIALIZED",
            "solution_claim": False,
        })
    return reports


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m imia.millennium_workspace")
    parser.add_argument("--directory", default="research/millennium")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    init = sub.add_parser("init")
    init.add_argument("problem_id", choices=[p.id for p in list_problems()])
    show = sub.add_parser("dashboard")
    show.add_argument("problem_id", nargs="?")
    args = parser.parse_args()
    root = Path(args.directory)
    if args.command == "list":
        result = [{"id": p.id, "title": p.title} for p in list_problems()]
    elif args.command == "init":
        result = {"created": str(initialize_workspace(args.problem_id, root))}
    elif args.problem_id:
        result = dashboard(load_workspace(root / f"{args.problem_id}.json"))
    else:
        result = all_dashboards(root)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
