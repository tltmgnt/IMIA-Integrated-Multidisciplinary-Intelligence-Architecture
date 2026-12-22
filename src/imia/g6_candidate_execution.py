"""G6 candidate-specific Lean execution with immutable, non-promoting evidence."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from imia.lean_sublemma_runner import verify_sublemma

SCHEMA = "imia.g6.candidate-execution.v1"


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def execute_candidate(
    candidate_id: str,
    source_path: str | Path,
    *,
    project_dir: str | Path,
    reviewed_specification: dict[str, Any] | str | Path,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """Execute one reviewed candidate and preserve its exact result, including failures."""
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise ValueError("candidate_id is required")
    result = verify_sublemma(
        source_path,
        project_dir=project_dir,
        approved_specification=reviewed_specification,
        timeout_seconds=timeout_seconds,
    )
    if result.get("status") not in {"LEAN_ACCEPTED", "LEAN_REJECTED", "TIMEOUT"}:
        raise ValueError("unexpected Lean execution status")
    payload = {
        "schema": SCHEMA,
        "candidate_id": candidate_id,
        "specification_id": result["specification_id"],
        "target_claim_id": result["target_claim_id"],
        "theorem_name": result["theorem_name"],
        "proposition": result.get("proposition"),
        "source_path": result.get("source_path"),
        "source_sha256": result["source_sha256"],
        "status": result["status"],
        "return_code": result.get("return_code"),
        "tool_output": {
            "stdout": result.get("stdout", ""),
            "stderr": result.get("stderr", ""),
            "axiom_report_line": result.get("axiom_report_line"),
        },
        "reviewer": result.get("reviewer"),
        "reviewed_at": result.get("reviewed_at"),
        "review_attestation": result.get("review_attestation"),
        "execution_recorded_at": datetime.now(timezone.utc).isoformat(),
        "proof_registry_mutated": False,
        "claim_promoted": False,
        "proof_validity": "NOT_ASSESSED",
        "millennium_problem_solved": False,
        "limitations": [
            "LEAN_ACCEPTED means only that Lean accepted the encoded declaration.",
            "The theorem statement must be independently checked against the target claim.",
            "Inspect imports and the reported axiom dependencies.",
            "The local Lean toolchain and project dependencies are trusted.",
            "This record does not establish originality, completeness, or a Millennium solution.",
        ],
    }
    return {"payload": payload, "sha256": _digest(payload)}


def verify_candidate_record(record: dict[str, Any]) -> dict[str, Any]:
    """Verify record integrity and conservative status invariants, not proof validity."""
    if not isinstance(record, dict) or set(record) != {"payload", "sha256"}:
        raise ValueError("invalid candidate execution record")
    payload = record["payload"]
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        raise ValueError("unsupported candidate execution schema")
    if payload.get("status") not in {"LEAN_ACCEPTED", "LEAN_REJECTED", "TIMEOUT"}:
        raise ValueError("invalid execution status")
    if payload.get("proof_registry_mutated") is not False or payload.get("claim_promoted") is not False:
        raise ValueError("execution evidence cannot promote claims")
    if payload.get("proof_validity") != "NOT_ASSESSED":
        raise ValueError("execution evidence cannot certify proof validity")
    return {
        "matches": _digest(payload) == record["sha256"],
        "candidate_id": payload.get("candidate_id"),
        "status": payload["status"],
        "proof_validity": "NOT_ASSESSED",
    }


def write_candidate_record(record: dict[str, Any], destination: str | Path) -> None:
    """Write a verified evidence envelope as human-readable JSON."""
    check = verify_candidate_record(record)
    if not check["matches"]:
        raise ValueError("candidate execution record digest mismatch")
    Path(destination).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
