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

WORKSPACE_SCHEMA_V1 = "imia.millennium.workspace.v1"
WORKSPACE_SCHEMA = "imia.millennium.workspace.v2"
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
        "research_questions": [],
        "hypotheses": [],
        "experiments": [],
        "evidence": [],
        "formal_checks": [],
        "research_notes": [],
        "governance": {
            "automatic_claim_promotion": False,
            "formal_check_is_sufficient_for_solution": False,
            "human_review_required": True,
        },
    }


def migrate_workspace(workspace: dict[str, Any]) -> dict[str, Any]:
    """Upgrade a v1 workspace additively without inventing research records."""
    if not isinstance(workspace, dict):
        raise TypeError("workspace must be a dictionary")
    if workspace.get("schema") == WORKSPACE_SCHEMA_V1:
        workspace["schema"] = WORKSPACE_SCHEMA
    if workspace.get("schema") == WORKSPACE_SCHEMA:
        workspace.setdefault("research_questions", [])
        workspace.setdefault("hypotheses", [])
        workspace.setdefault("experiments", [])
        workspace.setdefault("evidence", [])
        workspace.setdefault("formal_checks", [])
        workspace.setdefault("research_notes", [])
    return workspace


def _is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _next_record_id(prefix: str, base: str, existing: set[str]) -> str:
    candidate = f"{prefix}-{base}"
    suffix = 2
    while candidate in existing:
        candidate = f"{prefix}-{base}-{suffix}"
        suffix += 1
    return candidate


def validate_workspace(workspace: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(workspace, dict):
        return ["workspace must be a dictionary"]
    if workspace.get("schema") != WORKSPACE_SCHEMA:
        errors.append("unsupported or missing workspace schema")
    problem = workspace.get("problem")
    problem_id = problem.get("id") if isinstance(problem, dict) else None
    try:
        get_problem(problem_id)
    except (KeyError, TypeError):
        errors.append("workspace references an unknown problem")
    if workspace.get("solution_claim") is not False:
        errors.append("solution_claim must remain false in the research orchestrator")
    if workspace.get("claim_state") not in {
        "PROPOSED", "UNDER REVIEW", "SUPPORTED", "REPRODUCED",
        "REJECTED", "INCONCLUSIVE", "FURTHER TESTING",
    }:
        errors.append("invalid claim_state")
    collections = (
        "obligations", "research_questions", "hypotheses",
        "experiments", "evidence", "formal_checks",
    )
    for name in collections:
        if not isinstance(workspace.get(name), list):
            errors.append(f"{name} must be a list")
    if errors:
        return errors

    obligation_ids: set[str] = set()
    for obligation in workspace["obligations"]:
        if not isinstance(obligation, dict):
            errors.append("obligation records must be objects")
            continue
        oid = obligation.get("id")
        if not isinstance(oid, str) or not oid.strip() or oid in obligation_ids:
            errors.append(f"missing or duplicate obligation id: {oid!r}")
        obligation_ids.add(oid)
        if obligation.get("status") not in OBLIGATION_STATES:
            errors.append(f"invalid obligation status for {oid}")
        if not isinstance(obligation.get("statement"), str) or not obligation["statement"].strip():
            errors.append(f"obligation statement is missing for {oid}")
        if not isinstance(obligation.get("evidence_ids"), list):
            errors.append(f"obligation evidence_ids must be a list for {oid}")
        if not isinstance(obligation.get("formal_check_ids"), list):
            errors.append(f"obligation formal_check_ids must be a list for {oid}")

    question_ids: set[str] = set()
    for question in workspace["research_questions"]:
        if not isinstance(question, dict):
            errors.append("research question records must be objects")
            continue
        qid = question.get("id")
        if not isinstance(qid, str) or not qid.strip() or qid in question_ids:
            errors.append(f"missing or duplicate research question id: {qid!r}")
        question_ids.add(qid)
        for field_name in ("statement", "scope"):
            if not isinstance(question.get(field_name), str) or not question[field_name].strip():
                errors.append(f"research question {qid!r} has invalid {field_name}")
        if question.get("status") not in {"REGISTERED", "UNDER_REVIEW"}:
            errors.append(f"research question {qid!r} has invalid status")
        related = question.get("related_obligation_ids")
        if not isinstance(related, list) or any(item not in obligation_ids for item in related):
            errors.append(f"research question {qid!r} has invalid obligation references")
        if not isinstance(question.get("hypothesis_ids"), list):
            errors.append(f"research question {qid!r} hypothesis_ids must be a list")

    hypothesis_ids: set[str] = set()
    for hypothesis in workspace["hypotheses"]:
        if not isinstance(hypothesis, dict):
            errors.append("hypothesis records must be objects")
            continue
        hid = hypothesis.get("id")
        if not isinstance(hid, str) or not hid.strip() or hid in hypothesis_ids:
            errors.append(f"missing or duplicate hypothesis id: {hid!r}")
        hypothesis_ids.add(hid)
        if hypothesis.get("question_id") not in question_ids:
            errors.append(f"hypothesis {hid!r} references an unknown question")
        for field_name in ("statement", "falsifiable_prediction"):
            if not isinstance(hypothesis.get(field_name), str) or not hypothesis[field_name].strip():
                errors.append(f"hypothesis {hid!r} has invalid {field_name}")
        if hypothesis.get("status") not in {"PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REJECTED", "INCONCLUSIVE"}:
            errors.append(f"hypothesis {hid!r} has invalid status")
        if hypothesis.get("solution_claim") is not False:
            errors.append(f"hypothesis {hid!r} cannot assert a solution claim")
        for field_name in ("assumptions", "evidence_ids", "experiment_ids"):
            if not isinstance(hypothesis.get(field_name), list):
                errors.append(f"hypothesis {hid!r} {field_name} must be a list")

    evidence_ids: set[str] = set()
    for evidence in workspace["evidence"]:
        if not isinstance(evidence, dict):
            errors.append("evidence records must be objects")
            continue
        eid = evidence.get("id")
        if not isinstance(eid, str) or not eid.strip() or eid in evidence_ids:
            errors.append(f"missing or duplicate evidence id: {eid!r}")
        evidence_ids.add(eid)
        if not isinstance(evidence.get("evidence_type"), str) or not evidence["evidence_type"].strip():
            errors.append(f"evidence {eid!r} has invalid evidence_type")
        if not isinstance(evidence.get("source"), str) or not evidence["source"].strip():
            errors.append(f"evidence {eid!r} has invalid source")
        if not _is_sha256(evidence.get("payload_digest")):
            errors.append(f"evidence {eid!r} has invalid payload_digest")
        if not isinstance(evidence.get("provenance"), dict):
            errors.append(f"evidence {eid!r} provenance must be an object")
        if type(evidence.get("independently_verified")) is not bool:
            errors.append(f"evidence {eid!r} independently_verified must be boolean")
        if not isinstance(evidence.get("limitations"), list):
            errors.append(f"evidence {eid!r} limitations must be a list")

    experiment_ids: set[str] = set()
    for experiment in workspace["experiments"]:
        if not isinstance(experiment, dict):
            errors.append("experiment records must be objects")
            continue
        xid = experiment.get("id")
        if not isinstance(xid, str) or not xid.strip() or xid in experiment_ids:
            errors.append(f"missing or duplicate experiment id: {xid!r}")
        experiment_ids.add(xid)
        if experiment.get("hypothesis_id") not in hypothesis_ids:
            errors.append(f"experiment {xid!r} references an unknown hypothesis")
        for field_name in ("adapter_id", "adapter_version", "outcome", "scope"):
            if not isinstance(experiment.get(field_name), str) or not experiment[field_name].strip():
                errors.append(f"experiment {xid!r} has invalid {field_name}")
        for field_name in ("input_digest", "output_digest", "replay_digest"):
            if not _is_sha256(experiment.get(field_name)):
                errors.append(f"experiment {xid!r} has invalid {field_name}")
        if not isinstance(experiment.get("execution_identity"), dict):
            errors.append(f"experiment {xid!r} execution_identity must be an object")
        if not isinstance(experiment.get("limitations"), list):
            errors.append(f"experiment {xid!r} limitations must be a list")
        expected_replay = (
            "MATCHED" if experiment.get("output_digest") == experiment.get("replay_digest")
            else "DIVERGED"
        )
        if experiment.get("replay_status") != expected_replay:
            errors.append(f"experiment {xid!r} replay_status is inconsistent")
        if experiment.get("independent_reproduction") not in {"NOT_RUN", "REPRODUCED", "DIVERGED", "INCONCLUSIVE"}:
            errors.append(f"experiment {xid!r} has invalid independent_reproduction")
        if experiment.get("formal_proof") not in FORMAL_STATES:
            errors.append(f"experiment {xid!r} has invalid formal_proof")

    hypothesis_by_id = {
        item["id"]: item for item in workspace["hypotheses"] if isinstance(item, dict)
    }
    experiment_by_id = {
        item["id"]: item for item in workspace["experiments"] if isinstance(item, dict)
    }
    for question in workspace["research_questions"]:
        if not isinstance(question, dict):
            continue
        for hid in question.get("hypothesis_ids", []):
            linked = hypothesis_by_id.get(hid)
            if linked is None or linked.get("question_id") != question.get("id"):
                errors.append(f"research question {question.get('id')!r} has an invalid hypothesis link")
    for hypothesis in workspace["hypotheses"]:
        if not isinstance(hypothesis, dict):
            continue
        for eid in hypothesis.get("evidence_ids", []):
            if eid not in evidence_ids:
                errors.append(f"hypothesis {hypothesis.get('id')!r} references unknown evidence {eid!r}")
        for xid in hypothesis.get("experiment_ids", []):
            linked = experiment_by_id.get(xid)
            if linked is None or linked.get("hypothesis_id") != hypothesis.get("id"):
                errors.append(f"hypothesis {hypothesis.get('id')!r} has an invalid experiment link")
    for obligation in workspace["obligations"]:
        if not isinstance(obligation, dict):
            continue
        for eid in obligation.get("evidence_ids", []):
            if eid not in evidence_ids:
                errors.append(f"obligation {obligation.get('id')!r} references unknown evidence {eid!r}")
    for check in workspace["formal_checks"]:
        if not isinstance(check, dict):
            errors.append("formal check records must be objects")
            continue
        if check.get("id") not in {
            item for obligation in workspace["obligations"]
            if isinstance(obligation, dict) for item in obligation.get("formal_check_ids", [])
        }:
            errors.append("formal check record is not linked from an obligation")
    return errors


def load_workspace(path: str | Path) -> dict[str, Any]:
    workspace = migrate_workspace(json.loads(Path(path).read_text(encoding="utf-8")))
    errors = validate_workspace(workspace)
    if errors:
        raise ValueError("invalid workspace: " + "; ".join(errors))
    return workspace


def save_workspace(workspace: dict[str, Any], path: str | Path) -> None:
    migrate_workspace(workspace)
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


def add_research_question(
    workspace: dict[str, Any],
    statement: str,
    *,
    scope: str,
    related_obligation_ids: tuple[str, ...] = (),
) -> str:
    """Register a scoped research question without asserting an answer."""
    if not isinstance(statement, str) or not statement.strip():
        raise ValueError("research question statement must be non-empty")
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError("research question scope must be non-empty")
    if not isinstance(related_obligation_ids, tuple):
        raise TypeError("related_obligation_ids must be a tuple")
    known_obligations = {item["id"] for item in workspace["obligations"]}
    if any(item not in known_obligations for item in related_obligation_ids):
        raise ValueError("research question references an unknown obligation")
    base = _slug(statement)[:48] or "question"
    qid = _next_record_id(
        f"{workspace['problem']['id']}-question", base,
        {item["id"] for item in workspace["research_questions"]},
    )
    workspace["research_questions"].append({
        "id": qid,
        "statement": statement.strip(),
        "scope": scope.strip(),
        "status": "REGISTERED",
        "related_obligation_ids": list(related_obligation_ids),
        "hypothesis_ids": [],
        "created_at": _now(),
    })
    return qid


def add_hypothesis(
    workspace: dict[str, Any],
    question_id: str,
    statement: str,
    *,
    falsifiable_prediction: str,
    assumptions: tuple[str, ...] = (),
) -> str:
    """Register a falsifiable, non-promoting hypothesis against one question."""
    question = next(
        (item for item in workspace["research_questions"] if item["id"] == question_id),
        None,
    )
    if question is None:
        raise KeyError(f"unknown research question: {question_id}")
    if not isinstance(statement, str) or not statement.strip():
        raise ValueError("hypothesis statement must be non-empty")
    if not isinstance(falsifiable_prediction, str) or not falsifiable_prediction.strip():
        raise ValueError("falsifiable_prediction must be non-empty")
    if not isinstance(assumptions, tuple) or any(
        not isinstance(item, str) or not item.strip() for item in assumptions
    ):
        raise ValueError("assumptions must be a tuple of non-empty strings")
    base = _slug(statement)[:48] or "hypothesis"
    hid = _next_record_id(
        f"{workspace['problem']['id']}-hypothesis", base,
        {item["id"] for item in workspace["hypotheses"]},
    )
    workspace["hypotheses"].append({
        "id": hid,
        "question_id": question_id,
        "statement": statement.strip(),
        "falsifiable_prediction": falsifiable_prediction.strip(),
        "assumptions": list(assumptions),
        "status": "PROPOSED",
        "evidence_ids": [],
        "experiment_ids": [],
        "solution_claim": False,
        "created_at": _now(),
    })
    question["hypothesis_ids"].append(hid)
    return hid


def record_experiment(
    workspace: dict[str, Any],
    hypothesis_id: str,
    *,
    adapter_id: str,
    adapter_version: str,
    input_digest: str,
    output_digest: str,
    replay_digest: str,
    execution_identity: dict[str, Any],
    outcome: str,
    scope: str,
    limitations: tuple[str, ...],
    independent_reproduction: str = "NOT_RUN",
    formal_proof: str = "NOT_RUN",
) -> str:
    """Retain a bounded experiment record with explicit replay and proof boundaries."""
    hypothesis = next(
        (item for item in workspace["hypotheses"] if item["id"] == hypothesis_id),
        None,
    )
    if hypothesis is None:
        raise KeyError(f"unknown hypothesis: {hypothesis_id}")
    for name, value in (
        ("adapter_id", adapter_id), ("adapter_version", adapter_version),
        ("outcome", outcome), ("scope", scope),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty")
    for name, value in (
        ("input_digest", input_digest), ("output_digest", output_digest),
        ("replay_digest", replay_digest),
    ):
        if not _is_sha256(value):
            raise ValueError(f"{name} must be a lowercase SHA-256 digest")
    if not isinstance(execution_identity, dict):
        raise TypeError("execution_identity must be an object")
    if not isinstance(limitations, tuple) or any(
        not isinstance(item, str) or not item.strip() for item in limitations
    ):
        raise ValueError("limitations must be a tuple of non-empty strings")
    if independent_reproduction not in {"NOT_RUN", "REPRODUCED", "DIVERGED", "INCONCLUSIVE"}:
        raise ValueError("invalid independent_reproduction status")
    if formal_proof not in FORMAL_STATES:
        raise ValueError("invalid formal_proof status")
    replay_status = "MATCHED" if output_digest == replay_digest else "DIVERGED"
    base = f"{_slug(adapter_id)[:24]}-{output_digest[:12]}"
    xid = _next_record_id(
        f"{workspace['problem']['id']}-experiment", base,
        {item["id"] for item in workspace["experiments"]},
    )
    workspace["experiments"].append({
        "id": xid,
        "hypothesis_id": hypothesis_id,
        "adapter_id": adapter_id,
        "adapter_version": adapter_version,
        "input_digest": input_digest,
        "output_digest": output_digest,
        "replay_digest": replay_digest,
        "replay_status": replay_status,
        "execution_identity": execution_identity,
        "outcome": outcome,
        "status": "COMPLETED",
        "scope": scope,
        "limitations": list(limitations),
        "independent_reproduction": independent_reproduction,
        "formal_proof": formal_proof,
        "created_at": _now(),
    })
    hypothesis["experiment_ids"].append(xid)
    return xid


def record_evidence(
    workspace: dict[str, Any],
    *,
    evidence_type: str,
    source: str,
    payload_digest: str,
    provenance: dict[str, Any],
    limitations: tuple[str, ...],
    independently_verified: bool = False,
) -> str:
    """Register a content-addressed evidence record without implying authenticity."""
    if not isinstance(evidence_type, str) or not evidence_type.strip():
        raise ValueError("evidence_type must be non-empty")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("evidence source must be non-empty")
    if not _is_sha256(payload_digest):
        raise ValueError("payload_digest must be a lowercase SHA-256 digest")
    if not isinstance(provenance, dict):
        raise TypeError("provenance must be an object")
    if not isinstance(limitations, tuple) or any(
        not isinstance(item, str) or not item.strip() for item in limitations
    ):
        raise ValueError("limitations must be a tuple of non-empty strings")
    if type(independently_verified) is not bool:
        raise TypeError("independently_verified must be boolean")
    base = f"{_slug(evidence_type)[:24]}-{payload_digest[:12]}"
    eid = _next_record_id(
        f"{workspace['problem']['id']}-evidence", base,
        {item["id"] for item in workspace["evidence"]},
    )
    workspace["evidence"].append({
        "id": eid,
        "evidence_type": evidence_type,
        "source": source,
        "payload_digest": payload_digest,
        "provenance": provenance,
        "independently_verified": independently_verified,
        "verification_status": (
            "INDEPENDENTLY_VERIFIED" if independently_verified
            else "NOT_INDEPENDENTLY_VERIFIED"
        ),
        "source_authentication": "NOT_ESTABLISHED",
        "limitations": list(limitations),
        "recorded_at": _now(),
    })
    return eid


def attach_hypothesis_evidence(
    workspace: dict[str, Any],
    hypothesis_id: str,
    evidence_id: str,
) -> None:
    hypothesis = next(
        (item for item in workspace["hypotheses"] if item["id"] == hypothesis_id),
        None,
    )
    if hypothesis is None:
        raise KeyError(f"unknown hypothesis: {hypothesis_id}")
    if not any(item["id"] == evidence_id for item in workspace["evidence"]):
        raise KeyError(f"unknown evidence: {evidence_id}")
    if evidence_id not in hypothesis["evidence_ids"]:
        hypothesis["evidence_ids"].append(evidence_id)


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
    if not any(item.get("id") == evidence_id for item in workspace["evidence"]):
        raise KeyError(f"unknown evidence: {evidence_id}")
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
        "research_questions_total": len(workspace["research_questions"]),
        "hypotheses_total": len(workspace["hypotheses"]),
        "experiments_total": len(workspace["experiments"]),
        "evidence_records_total": len(workspace["evidence"]),
        "independently_verified_evidence_total": sum(
            item["independently_verified"] for item in workspace["evidence"]
        ),
        "experiments_replayed_total": sum(
            item["replay_status"] == "MATCHED" for item in workspace["experiments"]
        ),
        "independent_reproductions_total": sum(
            item["independent_reproduction"] == "REPRODUCED"
            for item in workspace["experiments"]
        ),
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



def register_obligation_claims(workspace: dict[str, Any], registry=None):
    """Create stable PROPOSED proof-registry claims for workspace obligations.

    Existing matching claims are preserved. A conflicting statement under a
    generated ID is rejected. This is registration/traceability, not proof.
    """
    from imia.proof_registry import Claim, ProofRegistry

    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = validate_workspace(workspace)
    if errors:
        raise ValueError("invalid workspace: " + "; ".join(errors))
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))

    claims = {item.id: item for item in registry.claims}
    revised = list(registry.claims)
    mapping: dict[str, str] = {}
    for obligation in workspace["obligations"]:
        claim_id = f"millennium:{workspace['problem']['id']}:{obligation['id']}"
        existing = claims.get(claim_id)
        if existing is not None:
            if existing.statement != obligation["statement"]:
                raise ValueError(f"registry claim statement conflicts with obligation: {claim_id}")
        else:
            revised.append(Claim(
                id=claim_id,
                statement=obligation["statement"],
                status="PROPOSED",
                evidence_ids=tuple(obligation.get("evidence_ids", ())),
                provenance=(f"millennium-workspace:{workspace['problem']['id']}",),
            ))
        obligation["claim_id"] = claim_id
        mapping[obligation["id"]] = claim_id

    linked = ProofRegistry(
        claims=revised,
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
    )
    errors = linked.validate()
    if errors:
        raise ValueError("linked proof registry is invalid: " + "; ".join(errors))
    workspace["proof_registry"] = linked.to_dict()
    return linked, mapping


def load_workspace_proof_registry(workspace: dict[str, Any]):
    """Load and validate the serialized proof registry linked to a workspace."""
    from imia.proof_registry import ProofRegistry

    data = workspace.get("proof_registry")
    if data is None:
        raise ValueError("workspace has no linked proof registry")
    registry = ProofRegistry.from_dict(data)
    errors = registry.validate()
    if errors:
        raise ValueError("linked proof registry is invalid: " + "; ".join(errors))
    return registry


def audit_workspace_obligation(
    workspace: dict[str, Any],
    obligation_id: str,
    registry,
    *,
    formal_check_id: str,
    required_assumption_ids: tuple[str, ...] = (),
    required_claim_ids: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Run the existing non-mutating prerequisite audit for one obligation."""
    from imia.prerequisite_audit import audit_theorem_prerequisites

    obligation = next(
        (item for item in workspace["obligations"] if item["id"] == obligation_id),
        None,
    )
    if obligation is None:
        raise KeyError(f"unknown obligation: {obligation_id}")
    claim_id = obligation.get("claim_id")
    if not claim_id:
        raise ValueError("obligation is not linked to a proof-registry claim")
    return audit_theorem_prerequisites(
        registry,
        claim_id=claim_id,
        formal_check_id=formal_check_id,
        required_assumption_ids=required_assumption_ids,
        required_claim_ids=required_claim_ids,
    )


def synchronize_formal_checks(workspace: dict[str, Any], registry) -> int:
    """Copy registry formal-check references into matching workspace obligations.

    The operation does not change obligation status or claim governance state.
    """
    from imia.proof_registry import ProofRegistry

    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    by_claim = {claim.id: claim for claim in registry.claims}
    checks = sorted(registry.formal_checks, key=lambda item: item.id)
    count = 0
    status_map = {
        "FORMAL_CHECK_PASSED": "PASSED",
        "FORMAL_CHECK_FAILED": "FAILED",
        "FORMAL_CHECK_NOT_RUN": "NOT_RUN",
    }
    for obligation in workspace["obligations"]:
        claim_id = obligation.get("claim_id")
        if not claim_id or claim_id not in by_claim:
            continue
        for check in checks:
            if check.claim_id != claim_id:
                continue
            if check.id not in obligation["formal_check_ids"]:
                obligation["formal_check_ids"].append(check.id)
                workspace["formal_checks"].append({
                    "id": check.id,
                    "obligation_id": obligation["id"],
                    "status": status_map[check.formal_check_status],
                    "recorded_at": _now(),
                    "source": "proof_registry",
                })
                count += 1
    return count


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
