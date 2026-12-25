"""Executable, non-certifying provenance audit for the six IMIA Millennium campaigns.

This audit joins the existing source register, statement-review registry,
research workspaces, candidate ledger, finite replay report, formalization
artifacts, and optional independent-reproduction receipts. It never runs a
Millennium proof, mutates a workspace, or promotes a mathematical claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .millennium import list_problems
from .millennium_audit_report import build_millennium_audit_report
from .millennium_artifact_store import verify_stored_artifact
from .millennium_review_registry import (
    build_millennium_review_registry,
    validate_millennium_review_registry,
)
from .millennium_sources import list_sources, validate_source_register

SCHEMA = "imia.paper1.six-campaign-provenance-audit.v1"
CAMPAIGN_IDS = {
    "riemann-hypothesis": "P1-RH",
    "p-vs-np": "P1-PNP",
    "navier-stokes": "P1-NS",
    "yang-mills-mass-gap": "P1-YM",
    "birch-swinnerton-dyer": "P1-BSD",
    "hodge-conjecture": "P1-HODGE",
}
DEFAULT_ROOT = Path(".")
DEFAULT_OUTPUT = Path("artifacts/paper1-provenance-audit")
REPLAY_PATH = Path("artifacts/millennium-replay/report.json")
CANDIDATE_PATH = Path("artifacts/millennium-candidates/candidates.json")
CAMPAIGN_CANDIDATE_DIR = Path("research/paper1/candidates")
PIPELINE_STAGES = {
    "statement_review": (Path("artifacts/millennium-extracted/review_tasks.json"), "tasks"),
    "obligation_registry": (Path("artifacts/millennium-obligations/registry.json"), "obligations"),
    "formalization_drafts": (Path("artifacts/millennium-formalization/drafts.json"), "specifications"),
    "strategy_graphs": (Path("artifacts/millennium-strategies/graphs.json"), "strategies"),
    "lemma_ledger": (Path("artifacts/millennium-lemma-ledger/ledger.json"), "problems"),
    "candidate_ledger": (CANDIDATE_PATH, "candidates"),
}
OFFICIAL_MANIFEST = Path("research/millennium/official_pdf_ingestion_manifest.json")
PAPER_CAMPAIGNS_PATH = Path("research/paper1/campaigns.json")
ARTIFACT_STORE = Path("artifacts/millennium")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    return _sha256_bytes(path.read_bytes())


def _file_record(path: Path, root: Path, role: str) -> dict[str, Any]:
    raw = path.read_bytes()
    try:
        display_path = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        display_path = str(path)
    return {
        "artifact_id": f"{role}:{_sha256_bytes(raw)[:16]}",
        "role": role,
        "path": display_path,
        "byte_count": len(raw),
        "sha256": _sha256_bytes(raw),
    }


def _load_json(path: Path) -> tuple[dict[str, Any] | list[Any] | None, str | None]:
    if not path.is_file():
        return None, None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, str(exc)
    if not isinstance(value, (dict, list)):
        return None, "JSON root must be an object or array"
    return value, None


def _git_commit(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True,
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = result.stdout.strip()
    return value if len(value) == 40 else None


def _git_worktree_clean(root: Path) -> bool | None:
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root, check=True,
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return not result.stdout.strip()


def _find_problem_candidates(ledger: dict[str, Any] | None, problem_id: str) -> list[dict[str, Any]]:
    if not ledger or ledger.get("schema") != "imia.millennium.candidates.v1":
        return []
    return [
        row for row in ledger.get("candidates", [])
        if row.get("problem_id") == problem_id
        or problem_id in str(row.get("candidate_id", ""))
    ]


def _find_per_campaign_candidate(
    root: Path, problem_id: str, campaign_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Bind the current per-campaign hypothesis record without promoting it."""
    path = root / CAMPAIGN_CANDIDATE_DIR / f"{problem_id}.json"
    record, error = _load_json(path)
    if not isinstance(record, dict):
        return [], ({"status": "INVALID", "path": path.as_posix(), "error": error}
                    if path.exists() else None)
    if (
        record.get("schema") != "imia.paper1.unrestricted-candidate-argument.v1"
        or record.get("problem_id") != problem_id
        or record.get("campaign_id") != campaign_id
    ):
        return [], {
            "status": "INVALID", "path": path.relative_to(root).as_posix(),
            "sha256": _sha256_file(path), "error": "candidate schema or campaign identity mismatch",
        }
    candidate_id = record.get("candidate_id") or (
        f"{campaign_id}:{record.get('primary_obligation') or 'candidate'}"
    )
    row = {
        "candidate_id": candidate_id,
        "problem_id": problem_id,
        "campaign_id": campaign_id,
        "candidate_title": record.get("candidate_title"),
        "status": record.get("status"),
        "argument_submitted": record.get("acceptance_state", {}).get("argument_submitted") is True,
        "formal_proof_submitted": record.get("acceptance_state", {}).get("formal_proof_submitted") is True,
        "proof_validity": "NOT_ASSESSED",
        "candidate_record_path": path.relative_to(root).as_posix(),
        "candidate_record_sha256": _sha256_file(path),
    }
    return [row], {
        "status": "PRESENT", "path": path.relative_to(root).as_posix(),
        "sha256": _sha256_file(path), "schema": record.get("schema"),
        "candidate_id": candidate_id, "candidate_status": record.get("status"),
        "argument_submitted": row["argument_submitted"],
        "formal_proof_submitted": row["formal_proof_submitted"],
    }


def _official_artifact(
    manifest: dict[str, Any] | None, problem_id: str, root: Path,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    if not manifest or manifest.get("schema") != "imia.millennium.official-pdf-ingestion.v1":
        return None, {"status": "NOT_INGESTED", "byte_integrity": "NOT_CHECKED"}
    rows = [row for row in manifest.get("records", []) if row.get("problem_id") == problem_id]
    if len(rows) != 1:
        return None, {"status": "MISSING_OR_AMBIGUOUS_MANIFEST_ENTRY", "byte_integrity": "NOT_CHECKED"}
    artifact = rows[0].get("artifact", {})
    store = root / ARTIFACT_STORE
    try:
        check = verify_stored_artifact(artifact, store_dir=store)
    except (OSError, ValueError, FileNotFoundError) as exc:
        return artifact, {"status": "ARTIFACT_UNAVAILABLE", "byte_integrity": "FAILED_OR_UNAVAILABLE", "detail": str(exc)}
    return artifact, {
        "status": "INGESTED",
        "byte_integrity": "PASS" if check.get("valid") else "FAIL",
        "verification": check,
        "retrieved_at_utc": manifest.get("retrieved_at_utc"),
    }


def _pipeline_stage(root: Path, path: Path, rows_key: str, problem_id: str) -> dict[str, Any]:
    absolute = root / path
    data, error = _load_json(absolute)
    if not absolute.is_file():
        return {"status": "MISSING", "artifact": None, "problem_records": [], "error": error}
    artifact = _file_record(absolute, root, "pipeline_artifact")
    if not isinstance(data, dict):
        return {"status": "INVALID", "artifact": artifact, "problem_records": [], "error": error or "unexpected JSON root"}
    rows = data.get(rows_key, [])
    if not isinstance(rows, list):
        return {"status": "INVALID", "artifact": artifact, "problem_records": [], "error": f"{rows_key} is not a list"}
    matched = [row for row in rows if isinstance(row, dict) and row.get("problem_id") == problem_id]
    return {
        "status": "PRESENT_AND_LINKED" if matched else "PRESENT_NO_MATCHING_ROW",
        "artifact": artifact,
        "problem_records": matched,
        "error": None,
    }


def _matching_replays(replay: dict[str, Any] | None, candidate_ids: set[str]) -> list[dict[str, Any]]:
    if not replay or not candidate_ids:
        return []
    return [
        row for row in replay.get("results", [])
        if row.get("candidate_id") in candidate_ids
    ]


def _problem_files(root: Path, problem_id: str) -> list[Path]:
    """Find explicit problem-keyed artifacts; generic shared Lean files are not attributed."""
    search_roots = (
        root / "artifacts/millennium-formalization",
        root / "artifacts/millennium-candidates",
        root / "artifacts/millennium-replay",
        root / "artifacts/millennium-independent-reproduction",
    )
    found: list[Path] = []
    for folder in search_roots:
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            if path.is_file() and problem_id in path.name:
                found.append(path)
    return sorted(set(found))



MATHEMATICAL_EVIDENCE_DIR = Path("research/paper1/evidence")
INDEPENDENT_REPRODUCTION_DIR = Path("research/paper1/reproductions")
ALLOWED_ARGUMENT_TYPES = {
    "GENERAL_THEOREM_ARGUMENT", "EQUIVALENT_FORMULATION",
    "STRUCTURAL_REDUCTION", "CONDITIONAL_RESULT",
    "COUNTEREXAMPLE_ANALYSIS", "FORMAL_PROOF",
    "UNRESOLVED_PROOF_OBLIGATION",
}



def _verified_relative_artifact(root: Path, artifact_path: Any, expected_sha256: Any) -> tuple[bool, str | None]:
    if not isinstance(artifact_path, str) or not artifact_path or not isinstance(expected_sha256, str):
        return False, "artifact path or digest is missing"
    candidate = (root / artifact_path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return False, "artifact path escapes the repository root"
    actual = _sha256_file(candidate)
    if actual is None:
        return False, "artifact file is missing"
    if actual != expected_sha256:
        return False, "artifact SHA-256 mismatch"
    return True, None


def _verified_relative_artifact(root: Path, artifact_path: Any, expected_sha256: Any) -> tuple[bool, str | None]:
    if not isinstance(artifact_path, str) or not artifact_path or not isinstance(expected_sha256, str):
        return False, "artifact path or digest is missing"
    candidate = (root / artifact_path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return False, "artifact path escapes the repository root"
    actual = _sha256_file(candidate)
    if actual is None:
        return False, "artifact file is missing"
    if actual != expected_sha256:
        return False, "artifact SHA-256 mismatch"
    return True, None

def _audit_mathematical_evidence(root: Path, problem_id: str, campaign_id: str) -> dict[str, Any]:
    """Validate general mathematical arguments without requiring finite runs."""
    path = root / MATHEMATICAL_EVIDENCE_DIR / f"{problem_id}.json"
    record, error = _load_json(path)
    if not isinstance(record, dict):
        return {"status": "NOT_SUBMITTED" if not path.exists() else "INVALID",
                "record_path": path.relative_to(root).as_posix() if path.exists() else None,
                "error": error, "argument_count": 0, "proof_obligations": [],
                "bounded_run_acceptance": "PROHIBITED"}
    arguments = record.get("arguments", [])
    obligations = record.get("proof_obligations", [])
    errors = []
    if record.get("schema") != "imia.paper1.general-mathematical-evidence.v1":
        errors.append("unsupported mathematical evidence schema")
    if record.get("problem_id") != problem_id or record.get("campaign_id") != campaign_id:
        errors.append("campaign identity mismatch")
    if not isinstance(arguments, list) or not isinstance(obligations, list):
        errors.append("arguments and proof_obligations must be arrays")
        arguments, obligations = [], []
    for index, argument in enumerate(arguments):
        if not isinstance(argument, dict) or argument.get("argument_type") not in ALLOWED_ARGUMENT_TYPES:
            errors.append(f"argument {index} has an unsupported argument_type")
        elif argument.get("argument_type") != "UNRESOLVED_PROOF_OBLIGATION":
            valid_artifact, artifact_error = _verified_relative_artifact(root, argument.get("artifact_path"), argument.get("artifact_sha256"))
            if not valid_artifact:
                errors.append(f"argument {index}: {artifact_error}")
    argument_ids = {item.get("argument_id") for item in arguments if isinstance(item, dict) and item.get("argument_id")}
    for index, obligation in enumerate(obligations):
        if not isinstance(obligation, dict) or not obligation.get("obligation_id") or not obligation.get("status"):
            errors.append(f"proof obligation {index} lacks an identifier or status")
        elif obligation.get("status") == "DISCHARGED":
            refs = obligation.get("argument_refs", [])
            if not isinstance(refs, list) or not refs or any(ref not in argument_ids for ref in refs):
                errors.append(f"proof obligation {index} is discharged without linked argument evidence")
        elif obligation.get("status") == "NOT_APPLICABLE_WITH_JUSTIFICATION" and not obligation.get("justification"):
            errors.append(f"proof obligation {index} lacks a not-applicable justification")
    if record.get("target_statement_status") not in {
        "NOT_FROZEN", "FROZEN_PENDING_SECOND_REVIEW", "FROZEN_AND_REVIEWED"
    }:
        errors.append("target_statement_status is invalid")
    if record.get("target_statement_status") == "FROZEN_AND_REVIEWED":
        statement = record.get("target_statement", {})
        for field in ("source_snapshot_sha256", "statement_transcription_path", "second_reviewer"):
            if not statement.get(field):
                errors.append(f"frozen target statement missing {field}")
    if record.get("target_statement_status") == "FROZEN_AND_REVIEWED":
        statement = record.get("target_statement", {})
        for field in ("source_snapshot_sha256", "statement_transcription_path", "second_reviewer"):
            if not statement.get(field):
                errors.append(f"frozen target statement missing {field}")
    return {"status": "INVALID" if errors else (
                "ARGUMENTS_SUBMITTED_REQUIRES_REVIEW" if arguments else "OBLIGATIONS_REGISTERED_NO_ARGUMENTS"),
            "record_path": path.relative_to(root).as_posix(),
            "record_sha256": _sha256_file(path),
            "target_statement_status": record.get("target_statement_status"),
            "argument_count": sum(1 for item in arguments if isinstance(item, dict) and item.get("argument_type") != "UNRESOLVED_PROOF_OBLIGATION"),
            "argument_types": sorted({item.get("argument_type") for item in arguments if isinstance(item, dict)}),
            "proof_obligations": obligations, "errors": errors,
            "bounded_run_acceptance": "PROHIBITED", "mathematical_claim_promotion": "NOT_AUTOMATIC"}


def _audit_independent_reproduction(root: Path, problem_id: str, campaign_id: str) -> dict[str, Any]:
    """Require independent reconstruction, not same-code replay."""
    path = root / INDEPENDENT_REPRODUCTION_DIR / f"{problem_id}.json"
    record, error = _load_json(path)
    if not isinstance(record, dict):
        return {"status": "NOT_SUBMITTED" if not path.exists() else "INVALID",
                "receipt_path": path.relative_to(root).as_posix() if path.exists() else None,
                "error": error, "record_valid": False, "independence_claim_declared": False}
    required = ("reproducer_id", "reproducer_affiliation", "conflict_declaration",
                "independent_implementation_description", "source_argument_sha256",
                "reproduction_artifact_path", "reproduction_artifact_sha256",
                "comparison_method", "review_decision")
    errors = []
    if record.get("schema") != "imia.paper1.independent-proof-reproduction.v1":
        errors.append("unsupported independent reproduction schema")
    if record.get("problem_id") != problem_id or record.get("campaign_id") != campaign_id:
        errors.append("campaign identity mismatch")
    errors.extend(f"missing {field}" for field in required if not record.get(field))
    if record.get("same_implementation_as_original") is not False:
        errors.append("independent implementation must be explicitly distinct")
    if record.get("same_operator_as_original") is not False:
        errors.append("independent operator must be explicitly distinct")
    artifact_ok, artifact_error = _verified_relative_artifact(root, record.get("reproduction_artifact_path"), record.get("reproduction_artifact_sha256"))
    if not artifact_ok:
        errors.append(f"reproduction artifact: {artifact_error}")
    evidence_path = root / MATHEMATICAL_EVIDENCE_DIR / f"{problem_id}.json"
    evidence_record, _ = _load_json(evidence_path)
    source_digests = {item.get("artifact_sha256") for item in evidence_record.get("arguments", []) if isinstance(item, dict)} if isinstance(evidence_record, dict) else set()
    if record.get("source_argument_sha256") not in source_digests:
        errors.append("source argument digest does not match a submitted campaign argument")
    artifact_ok, artifact_error = _verified_relative_artifact(root, record.get("reproduction_artifact_path"), record.get("reproduction_artifact_sha256"))
    if not artifact_ok:
        errors.append(f"reproduction artifact: {artifact_error}")
    evidence_path = root / MATHEMATICAL_EVIDENCE_DIR / f"{problem_id}.json"
    evidence_record, _ = _load_json(evidence_path)
    source_digests = {item.get("artifact_sha256") for item in evidence_record.get("arguments", []) if isinstance(item, dict)} if isinstance(evidence_record, dict) else set()
    if record.get("source_argument_sha256") not in source_digests:
        errors.append("source argument digest does not match a submitted campaign argument")
    if record.get("reconstruction_scope") not in {"FULL_ARGUMENT", "NAMED_LEMMAS_ONLY", "FORMAL_PROOF_RECHECK"}:
        errors.append("reconstruction_scope is invalid")
    if record.get("review_decision") not in {"PENDING", "ACCEPTED", "REJECTED", "NEEDS_REVISION"}:
        errors.append("review_decision is invalid")
    return {"status": "INVALID" if errors else (
                "INDEPENDENT_REPRODUCTION_ACCEPTED_PENDING_EXTERNAL_CONFIRMATION"
                if record.get("review_decision") == "ACCEPTED" else "REPRODUCTION_SUBMITTED_REQUIRES_REVIEW"),
            "receipt_path": path.relative_to(root).as_posix(), "receipt_sha256": _sha256_file(path),
            "reproducer_id": record.get("reproducer_id"), "reconstruction_scope": record.get("reconstruction_scope"),
            "review_decision": record.get("review_decision"), "record_valid": not errors, "independence_claim_declared": not errors,
            "errors": errors, "mathematical_claim_promotion": "NOT_AUTOMATIC"}

def build_six_campaign_audit(root: str | Path = DEFAULT_ROOT) -> dict[str, Any]:
    """Inspect existing repository artifacts and return six bounded dossiers."""
    repo_root = Path(root).resolve()
    commit = _git_commit(repo_root)
    worktree_clean = _git_worktree_clean(repo_root)
    paper_registry, paper_registry_error = _load_json(repo_root / PAPER_CAMPAIGNS_PATH)
    registered_campaign_ids = {
        row.get("campaign_id") for row in paper_registry.get("campaigns", [])
    } if isinstance(paper_registry, dict) else set()
    expected_campaign_ids = set(CAMPAIGN_IDS.values())
    campaign_registry_errors = []
    if paper_registry_error:
        campaign_registry_errors.append(paper_registry_error)
    if registered_campaign_ids != expected_campaign_ids:
        campaign_registry_errors.append("Paper 1 campaign registry does not match the six audit dossier IDs")
    sources = {item.problem_id: item for item in list_sources()}
    source_errors = validate_source_register()
    review = build_millennium_review_registry()
    review_errors = validate_millennium_review_registry(review)
    workspace_report = build_millennium_audit_report(repo_root / "research/millennium")
    workspace_context_files = sorted((repo_root / "research/millennium").glob("*.md"))
    workspace_context_records = [
        _file_record(path, repo_root, "shared_millennium_workspace_context")
        for path in workspace_context_files if path.is_file()
    ]

    official_manifest, official_manifest_error = _load_json(repo_root / OFFICIAL_MANIFEST)
    candidate_ledger, candidate_error = _load_json(repo_root / CANDIDATE_PATH)
    replay_report, replay_error = _load_json(repo_root / REPLAY_PATH)
    if not isinstance(official_manifest, dict):
        official_manifest = None
    if not isinstance(candidate_ledger, dict):
        candidate_ledger = None
    if not isinstance(replay_report, dict):
        replay_report = None

    review_by_id = {row["problem_id"]: row for row in review["records"]}
    workspace_by_id = {row["problem_id"]: row for row in workspace_report["tracks"]}
    dossiers: list[dict[str, Any]] = []

    for problem in list_problems():
        problem_id = problem.id
        source = sources[problem_id]
        workspace_path = repo_root / "research/millennium" / f"{problem_id}.json"
        workspace_exists = workspace_path.is_file()
        workspace_record = (
            _file_record(workspace_path, repo_root, "research_workspace")
            if workspace_exists else None
        )
        workspace_audit = workspace_by_id[problem_id]
        official, official_check = _official_artifact(official_manifest, problem_id, repo_root)
        pipeline = {
            name: _pipeline_stage(repo_root, path, rows_key, problem_id)
            for name, (path, rows_key) in PIPELINE_STAGES.items()
        }
        extraction_path = repo_root / "artifacts/millennium-extracted" / f"{problem_id}.json"
        extraction_record = (
            _file_record(extraction_path, repo_root, "statement_extraction")
            if extraction_path.is_file() else None
        )
        candidates = _find_problem_candidates(candidate_ledger, problem_id)
        candidate_record = None
        if not candidates:
            candidates, candidate_record = _find_per_campaign_candidate(
                repo_root, problem_id, CAMPAIGN_IDS[problem_id]
            )
        candidate_ids = {str(row["candidate_id"]) for row in candidates if row.get("candidate_id")}
        extraction_data, _ = _load_json(extraction_path) if extraction_record else (None, None)
        review_task_rows = pipeline["statement_review"]["problem_records"]
        obligation_rows = pipeline["obligation_registry"]["problem_records"]
        formalization_rows = pipeline["formalization_drafts"]["problem_records"]
        strategy_rows = pipeline["strategy_graphs"]["problem_records"]
        lemma_problem_rows = pipeline["lemma_ledger"]["problem_records"]
        extraction_sha = _sha256_file(extraction_path) if extraction_record else None
        review_tasks_path = repo_root / PIPELINE_STAGES["statement_review"][0]
        obligations_path = repo_root / PIPELINE_STAGES["obligation_registry"][0]
        drafts_path = repo_root / PIPELINE_STAGES["formalization_drafts"][0]
        strategies_path = repo_root / PIPELINE_STAGES["strategy_graphs"][0]
        ledger_path = repo_root / PIPELINE_STAGES["lemma_ledger"][0]
        obligations_data, _ = _load_json(obligations_path)
        drafts_data, _ = _load_json(drafts_path)
        strategies_data, _ = _load_json(strategies_path)
        ledger_data, _ = _load_json(ledger_path)
        official_sha = official.get("sha256") if official else None
        task = review_task_rows[0] if len(review_task_rows) == 1 else None
        lineage_edges = [
            {
                "edge": "official_pdf_to_text_extraction",
                "status": "PASS" if official_check.get("byte_integrity") == "PASS"
                    and official_sha and isinstance(extraction_data, dict)
                    and extraction_data.get("source_sha256") == official_sha else "MISSING_OR_DIGEST_MISMATCH",
                "source_sha256": official_sha,
                "output_sha256": extraction_sha,
            },
            {
                "edge": "text_extraction_to_review_task",
                "status": "PASS" if task and extraction_sha
                    and task.get("extraction_sha256") == extraction_sha
                    and task.get("source_sha256") == official_sha else "MISSING_OR_DIGEST_MISMATCH",
                "source_sha256": extraction_sha,
                "declared_input_sha256": task.get("extraction_sha256") if task else None,
            },
            {
                "edge": "review_tasks_to_obligation_registry",
                "status": "PASS" if review_tasks_path.is_file() and obligations_path.is_file()
                    and isinstance(obligations_data, dict) and obligation_rows
                    and obligations_data.get("review_tasks_sha256") == _sha256_file(review_tasks_path)
                    else "MISSING_OR_DIGEST_MISMATCH",
                "source_sha256": _sha256_file(review_tasks_path),
                "declared_input_sha256": obligations_data.get("review_tasks_sha256") if isinstance(obligations_data, dict) else None,
            },
            {
                "edge": "obligation_registry_to_formalization_draft",
                "status": "PASS" if obligations_path.is_file() and drafts_path.is_file()
                    and isinstance(drafts_data, dict) and formalization_rows
                    and drafts_data.get("registry_sha256") == _sha256_file(obligations_path)
                    else "MISSING_OR_DIGEST_MISMATCH",
                "source_sha256": _sha256_file(obligations_path),
                "declared_input_sha256": drafts_data.get("registry_sha256") if isinstance(drafts_data, dict) else None,
            },
            {
                "edge": "formalization_draft_to_strategy_graph",
                "status": "PASS" if drafts_path.is_file() and strategies_path.is_file()
                    and isinstance(strategies_data, dict) and strategy_rows
                    and strategies_data.get("drafts_sha256") == _sha256_file(drafts_path)
                    else "MISSING_OR_DIGEST_MISMATCH",
                "source_sha256": _sha256_file(drafts_path),
                "declared_input_sha256": strategies_data.get("drafts_sha256") if isinstance(strategies_data, dict) else None,
            },
            {
                "edge": "strategy_graph_to_lemma_ledger",
                "status": "PASS" if strategies_path.is_file() and ledger_path.is_file()
                    and isinstance(ledger_data, dict) and lemma_problem_rows
                    and ledger_data.get("graphs_sha256") == _sha256_file(strategies_path)
                    else "MISSING_OR_DIGEST_MISMATCH",
                "source_sha256": _sha256_file(strategies_path),
                "declared_input_sha256": ledger_data.get("graphs_sha256") if isinstance(ledger_data, dict) else None,
            },
            {
                "edge": "strategy_graph_to_candidate_ledger",
                "status": (
                    "PER_CAMPAIGN_CANDIDATE_RECORD_PRESENT_NOT_PIPELINE_LINKED"
                    if candidate_record and candidate_record.get("status") == "PRESENT"
                    else "PASS_EMPTY_CANDIDATE_SET"
                    if candidate_ledger is not None and strategies_path.is_file()
                    and drafts_path.is_file() and not candidates
                    and candidate_ledger.get("graphs_sha256") == _sha256_file(strategies_path)
                    and candidate_ledger.get("drafts_sha256") == _sha256_file(drafts_path)
                    else "PASS_CANDIDATES_PRESENT"
                    if candidate_ledger is not None and candidates
                    and strategies_path.is_file() and drafts_path.is_file()
                    and candidate_ledger.get("graphs_sha256") == _sha256_file(strategies_path)
                    and candidate_ledger.get("drafts_sha256") == _sha256_file(drafts_path)
                    else "MISSING_OR_DIGEST_MISMATCH"
                ),
                "source_sha256": _sha256_file(strategies_path),
                "declared_input_sha256": candidate_ledger.get("graphs_sha256") if candidate_ledger else None,
                "candidate_count": len(candidates),
                "candidate_record": candidate_record,
            },
        ]
        replay_rows = _matching_replays(replay_report, candidate_ids)
        unchecked_ids = set(replay_report.get("unchecked_candidate_ids", [])) if replay_report else set()
        candidates_unchecked = sorted(candidate_ids & unchecked_ids)
        replay_outcomes = [
            row.get("replay", {}).get("matches")
            for row in replay_rows if isinstance(row.get("replay"), dict)
        ]
        replay_all_exact = bool(replay_outcomes) and all(value is True for value in replay_outcomes)
        replay_has_discrepancy = any(value is False for value in replay_outcomes)
        reproduction_path = (
            repo_root / "artifacts/millennium-independent-reproduction"
            / f"{problem_id}.json"
        )
        lineage_edges.extend([
            {
                "edge": "candidate_ledger_to_finite_replay",
                "status": "REPLAY_RESULT_LINKED_WITH_DISCREPANCY" if replay_has_discrepancy
                    else "REPLAY_RESULT_LINKED_EXACT" if replay_all_exact
                    else "REPLAY_RESULT_LINKED_OUTCOME_UNKNOWN" if replay_rows
                    else "CANDIDATE_IDS_LISTED_UNCHECKED" if candidates_unchecked
                    else "NO_REPLAY_ENTRY" if candidates else "NO_CANDIDATE_TO_REPLAY",
                "candidate_ids": sorted(candidate_ids),
                "replay_result_count": len(replay_rows),
                "unchecked_candidate_ids": candidates_unchecked,
            },
            {
                "edge": "finite_replay_to_independent_reproduction",
                "status": "REPRODUCTION_RECEIPT_PRESENT_REQUIRES_EXTERNAL_REVIEW"
                    if reproduction_path.is_file() else "NOT_REPRODUCED",
                "reproduction_receipt_present": reproduction_path.is_file(),
            },
        ])
        replay_file = repo_root / REPLAY_PATH
        replay_report_bound = replay_file.is_file()
        replay_record = (
            _file_record(replay_file, repo_root, "finite_replay_report")
            if replay_report_bound else None
        )
        specific_files = _problem_files(repo_root, problem_id)
        specific_records = [
            _file_record(path, repo_root, "problem_scoped_artifact")
            for path in specific_files
        ]

        mathematical_evidence = _audit_mathematical_evidence(repo_root, problem_id, CAMPAIGN_IDS[problem_id])
        independent_proof_reproduction = _audit_independent_reproduction(repo_root, problem_id, CAMPAIGN_IDS[problem_id])
        reproduction, reproduction_error = _load_json(reproduction_path)
        reproduction_valid = bool(
            isinstance(reproduction, dict)
            and reproduction.get("schema") == "imia.millennium.independent-reproduction.v1"
            and reproduction.get("status") == "REPRODUCED"
            and reproduction.get("independent_environment") is True
            and reproduction.get("output_sha256")
        )

        blockers: list[str] = []
        if source_errors:
            blockers.append("SOURCE_REGISTER_INVALID")
        if campaign_registry_errors:
            blockers.append("PAPER_CAMPAIGN_REGISTRY_INVALID")
        if not official or official_check["byte_integrity"] != "PASS":
            blockers.append("OFFICIAL_SOURCE_BYTES_NOT_VERIFIED")
        if not workspace_exists:
            blockers.append("WORKSPACE_NOT_INITIALIZED")
        elif workspace_audit["workspace_status"] != "AUDITED":
            blockers.append("WORKSPACE_INVALID")
        if mathematical_evidence["status"] in {"NOT_SUBMITTED", "INVALID"} or mathematical_evidence["argument_count"] == 0:
            blockers.append("NO_GENERAL_MATHEMATICAL_ARGUMENT_SUBMITTED")
        if not independent_proof_reproduction["record_valid"] or independent_proof_reproduction.get("review_decision") != "ACCEPTED":
            blockers.append("INDEPENDENT_PROOF_REPRODUCTION_NOT_ACCEPTED")
        if any(item.get("status") not in {"DISCHARGED", "NOT_APPLICABLE_WITH_JUSTIFICATION"} for item in mathematical_evidence.get("proof_obligations", [])):
            blockers.append("UNRESOLVED_MATHEMATICAL_PROOF_OBLIGATIONS")
        if review_errors:
            blockers.append("STATEMENT_REVIEW_REGISTRY_INVALID")

        inputs: list[dict[str, Any]] = []
        if official and official.get("sha256"):
            inputs.append({
                "artifact_id": official.get("artifact_id", f"clay-pdf:{problem_id}"),
                "role": "official_clay_statement_pdf",
                "path": official.get("storage_path"),
                "byte_count": official.get("byte_count"),
                "sha256": official.get("sha256"),
                "source_reference": official.get("source_url"),
            })
        if workspace_record:
            inputs.append({**workspace_record, "source_reference": "repository workspace"})
        inputs.extend(workspace_context_records)
        if extraction_record:
            inputs.append(extraction_record)
        for stage in pipeline.values():
            if stage["artifact"]:
                inputs.append(stage["artifact"])

        outputs: list[dict[str, Any]] = []
        if replay_record:
            outputs.append(replay_record)
        outputs.extend(specific_records)

        dossier = {
            "schema": "imia.paper1.campaign-audit-dossier.v1",
            "campaign_id": CAMPAIGN_IDS[problem_id],
            "campaign_registry_path": PAPER_CAMPAIGNS_PATH.as_posix(),
            "dossier_output_path": f"artifacts/paper1-provenance-audit/dossiers/{problem_id}.json",
            "problem_id": problem_id,
            "problem_title": problem.title,
            "audit_status": "BLOCKED_MISSING_PROVENANCE" if blockers else "EVIDENCE_CHAIN_PRESENT_REQUIRES_REVIEW",
            "repository": {
                "url": "https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
                "commit": commit,
                "working_tree_clean": worktree_clean,
            },
            "official_source": {
                "problem_page": source.clay_problem_page,
                "statement_pdf_url": source.official_description_url,
                "source_register_status": source.source_status,
                "artifact_status": official_check,
            },
            "statement_review": {
                "registry_schema": review.get("schema"),
                "status_as_of": review.get("status_as_of"),
                "transcription_state": review_by_id[problem_id]["transcription_state"],
                "structural_status": review_by_id[problem_id]["comparison"]["structural_status"],
                "outstanding_items": review_by_id[problem_id]["outstanding_items"],
                "semantic_equivalence": "NOT_ASSESSED",
                "proof_validity": "NOT_ASSESSED",
            },
            "workspace": {
                "status": workspace_audit["workspace_status"],
                "artifact": workspace_record,
                "shared_context_artifacts": workspace_context_records,
                "shared_context_is_problem_specific": False,
                "obligations_total": workspace_audit["obligations_total"],
                "evidence_links": workspace_audit["evidence_links"],
                "formal_checks_by_status": workspace_audit["formal_checks_by_status"],
                "structurally_valid": workspace_audit["structurally_valid"],
                "audit_errors": workspace_audit["audit_errors"],
            },
            "pipeline": {
                "statement_extraction": {"status": "PRESENT" if extraction_record else "MISSING", "artifact": extraction_record},
                "stages": pipeline,
                "lineage_edges": lineage_edges,
            },
            "candidate": {
                "status": (
                    "LINKED" if candidates and candidate_ledger is not None
                    else "PER_CAMPAIGN_RESEARCH_HYPOTHESIS_LINKED" if candidates and candidate_record
                    else "NO_CANDIDATE_DERIVED" if candidate_ledger is not None
                    else "LEDGER_NOT_AVAILABLE"
                ),
                "candidate_count": len(candidates),
                "candidate_ids": sorted(candidate_ids),
                "candidate_records": candidates,
                "per_campaign_record": candidate_record,
                "proof_validity": candidate_ledger.get("proof_validity", "NOT_ASSESSED") if candidate_ledger else "NOT_ASSESSED",
            },
            "finite_replay": {
                "status": (
                    "PARTIAL_REPLAY_WITH_DISCREPANCY" if replay_rows and candidates_unchecked and replay_has_discrepancy
                    else "PARTIAL_REPLAY" if replay_rows and candidates_unchecked
                    else "REPLAY_EXECUTED_WITH_DISCREPANCY" if replay_has_discrepancy
                    else "REPLAY_EXECUTED_EXACT_MATCH" if replay_all_exact
                    else "REPLAY_EXECUTED_OUTCOME_UNKNOWN" if replay_rows
                    else "CANDIDATES_LISTED_UNCHECKED" if candidates_unchecked
                    else "NOT_REPLAYED"
                ),
                "report_artifact": replay_record,
                "results": replay_rows,
                "unchecked_candidate_ids": candidates_unchecked,
                "proof_validity": "NOT_ASSESSED",
                "predicate_registry_scope": "TOY_INTEGER_SQUARE_NONNEGATIVE_ONLY",
                "candidate_semantic_correspondence": "NOT_ESTABLISHED",
                "campaign_mathematical_verification": "NOT_PERFORMED",
                "manifest_error": replay_error,
            },
            "problem_scoped_artifacts": specific_records,
            "mathematical_evidence": mathematical_evidence,
            "independent_proof_reproduction": independent_proof_reproduction,
            "independent_reproduction": {
                "status": "DECLARED_RECEIPT_PRESENT_UNVERIFIED" if reproduction_valid else "NOT_REPRODUCED",
                "receipt_path": str(reproduction_path.relative_to(repo_root)) if reproduction_path.is_file() else None,
                "receipt_error": reproduction_error,
                "independent_environment": reproduction.get("independent_environment") if isinstance(reproduction, dict) else None,
                "output_sha256": reproduction.get("output_sha256") if isinstance(reproduction, dict) else None,
                "external_review_required": True,
            },
            "inputs": inputs,
            "outputs": outputs,
            "lineage": {
                "official_source_bytes_verified": official_check["byte_integrity"] == "PASS",
                "pinned_repository_commit_available": commit is not None,
                "workspace_bound": workspace_record is not None,
                "candidate_bound": bool(candidates),
                "replay_report_bound": replay_report_bound,
                "replay_bound": bool(replay_rows),
                "independent_reproduction_receipt_present": reproduction_valid,
                "end_to_end_chain_complete": not blockers,
            },
            "blockers": sorted(set(blockers)),
            "claim_boundary": {
                "campaign_result_claim": "NONE_UNLESS_REVIEWED",
                "bounded_computation_is_not_target_theorem": True,
                "bounded_runs_are_not_campaign_acceptance_basis": True,
                "primary_evidence_mode": "UNRESTRICTED_MATHEMATICAL_ARGUMENT",
                "solution_claim": False,
                "proof_complete": False,
                "millennium_problem_resolution": "NOT_ASSESSED",
            },
        }
        dossier["dossier_sha256"] = _sha256_bytes(
            json.dumps(dossier, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        )
        dossiers.append(dossier)

    report = {
        "schema": SCHEMA,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository_commit": commit,
        "execution_context": {
            "command": "python scripts/audit_paper1_campaigns.py",
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "ci": bool(os.environ.get("GITHUB_ACTIONS")),
            "workflow": os.environ.get("GITHUB_WORKFLOW"),
            "run_id": os.environ.get("GITHUB_RUN_ID"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "workflow_run_url": (
                f"https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/actions/runs/{os.environ.get('GITHUB_RUN_ID')}"
                if os.environ.get("GITHUB_RUN_ID") else None
            ),
            "working_tree_clean": worktree_clean,
        },
        "source_register_errors": source_errors,
        "paper_campaign_registry_errors": campaign_registry_errors,
        "statement_review_errors": review_errors,
        "workspace_report_sha256": workspace_report["report_sha256"],
        "input_errors": {
            "official_manifest": official_manifest_error,
            "candidate_ledger": candidate_error,
            "replay_report": replay_error,
        },
        "summary": {
            "campaigns_total": len(dossiers),
            "statement_extractions_present": sum(item["pipeline"]["statement_extraction"]["artifact"] is not None for item in dossiers),
            "formalization_drafts_linked": sum(item["pipeline"]["stages"]["formalization_drafts"]["status"] == "PRESENT_AND_LINKED" for item in dossiers),
            "strategy_graphs_linked": sum(item["pipeline"]["stages"]["strategy_graphs"]["status"] == "PRESENT_AND_LINKED" for item in dossiers),
            "lemma_ledger_problem_summaries_linked": sum(item["pipeline"]["stages"]["lemma_ledger"]["status"] == "PRESENT_AND_LINKED" for item in dossiers),
            "campaigns_blocked": sum(item["audit_status"] == "BLOCKED_MISSING_PROVENANCE" for item in dossiers),
            "official_sources_byte_verified": sum(item["lineage"]["official_source_bytes_verified"] for item in dossiers),
            "workspaces_bound": sum(item["lineage"]["workspace_bound"] for item in dossiers),
            "candidates_bound": sum(item["lineage"]["candidate_bound"] for item in dossiers),
            "replays_bound": sum(item["lineage"]["replay_bound"] for item in dossiers),
            "replay_exact_campaigns": sum(item["finite_replay"]["status"] == "REPLAY_EXECUTED_EXACT_MATCH" for item in dossiers),
            "replay_discrepancy_campaigns": sum("DISCREPANCY" in item["finite_replay"]["status"] for item in dossiers),
            "independent_reproduction_receipts": sum(item["lineage"]["independent_reproduction_receipt_present"] for item in dossiers),
            "solutions_claimed": 0,
            "proofs_complete": 0,
        },
        "dossiers": dossiers,
        "interpretation": [
            "This is a repository artifact/provenance audit, not a proof checker.",
            "Finite replay is optional diagnostic metadata and is not a campaign acceptance criterion.",
            "Primary campaign evidence must be unrestricted mathematical arguments tied to explicit proof obligations.",
            "Independent proof reproduction requires a distinct implementation and operator; same-code replay is insufficient.",
            "A Lean build or formal-check record does not establish fidelity to the official theorem without statement review.",
            "Independent reproduction receipts are declarations until externally reviewed and independently provisioned.",
            "No Millennium problem is marked solved, proof-complete, or prize-eligible.",
        ],
    }
    report["report_sha256"] = _sha256_bytes(
        json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    )
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# IMIA Paper 1.0 — Six-Campaign Provenance Audit", "",
        f"Report SHA-256: `{report['report_sha256']}`",
        f"Repository commit: `{report.get('repository_commit') or 'UNAVAILABLE'}`", "",
        "## Portfolio summary", "",
        f"- Campaigns: {summary['campaigns_total']}",
        f"- Statement extractions present: {summary['statement_extractions_present']}/6",
        f"- Formalization drafts linked: {summary['formalization_drafts_linked']}/6",
        f"- Strategy graphs linked: {summary['strategy_graphs_linked']}/6",
        f"- Lemma-ledger problem summaries linked: {summary['lemma_ledger_problem_summaries_linked']}/6",
        f"- Blocked: {summary['campaigns_blocked']}",
        f"- Official source PDFs byte-verified: {summary['official_sources_byte_verified']}/6",
        f"- Workspaces bound: {summary['workspaces_bound']}/6",
        f"- Candidate records bound: {summary['candidates_bound']}/6",
        f"- Finite replay records bound: {summary['replays_bound']}/6",
        f"- Independent reproduction receipts: {summary['independent_reproduction_receipts']}/6",
        "- Solutions claimed: 0",
        "- Complete proofs: 0", "",
        "## Per-campaign audit", "",
        "| Campaign | Source bytes | Workspace | Candidate | Replay | Reproduction | Audit status |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["dossiers"]:
        lines.append(
            f"| {row['problem_title']} | {'PASS' if row['lineage']['official_source_bytes_verified'] else 'MISSING'} "
            f"| {row['workspace']['status']} | {row['candidate']['status']} "
            f"| {row['finite_replay']['status']} | {row['independent_reproduction']['status']} "
            f"| {row['audit_status']} |"
        )
    lines.extend(["", "## Blockers", ""])
    for row in report["dossiers"]:
        lines.append(f"### {row['problem_title']}")
        lines.extend(f"- {item}" for item in row["blockers"] or ["No mechanical blockers; human review still required."])
        lines.append("")
    lines.extend(["## Interpretation", ""])
    lines.extend(f"- {item}" for item in report["interpretation"])
    return "\n".join(lines) + "\n"


def write_audit(
    root: str | Path = DEFAULT_ROOT,
    output_dir: str | Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    repo_root = Path(root).resolve()
    out = Path(output_dir)
    if not out.is_absolute():
        out = repo_root / out
    report = build_six_campaign_audit(repo_root)
    dossier_dir = out / "dossiers"
    dossier_dir.mkdir(parents=True, exist_ok=True)
    for dossier in report["dossiers"]:
        path = dossier_dir / f"{dossier['problem_id']}.json"
        path.write_text(json.dumps(dossier, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "audit.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "audit.md").write_text(render_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--strict-integrity",
        action="store_true",
        help="exit nonzero when a declared source-to-output digest edge fails",
    )
    args = parser.parse_args()
    report = write_audit(args.root, args.output_dir)
    print(json.dumps({"report_sha256": report["report_sha256"], "summary": report["summary"],
                      "output_dir": str(args.output_dir)}, indent=2, sort_keys=True))
    if args.strict_integrity:
        failures = [
            f"{dossier['problem_id']}:{edge['edge']}"
            for dossier in report["dossiers"]
            for edge in dossier["pipeline"]["lineage_edges"]
            if edge["status"] == "MISSING_OR_DIGEST_MISMATCH"
        ]
        registry_errors = (
            report["source_register_errors"]
            + report["paper_campaign_registry_errors"]
            + report["statement_review_errors"]
        )
        if failures or registry_errors:
            raise SystemExit(
                "provenance integrity gate failed: "
                + "; ".join(failures + registry_errors)
            )


if __name__ == "__main__":
    main()
