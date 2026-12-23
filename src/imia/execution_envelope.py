"""Persistent, hash-chained campaign execution envelopes.

The ledger records what ran and what was observed. SHA-256 digests provide
integrity checks, not authentication, scientific validity, or theorem proofs.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SCHEMA = "imia.execution-envelope.v1"
LEDGER_SCHEMA = "imia.execution-ledger.v1"
STATUSES = {"COMPLETED", "FAILED", "TIMED_OUT"}
REPLAY_KINDS = {"NONE", "SAME_RUNTIME", "INDEPENDENT_IMPLEMENTATION", "INDEPENDENT_ENVIRONMENT"}


def canonical_json(value: Any) -> str:
    """Serialize finite JSON-compatible values deterministically."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def create_execution_envelope(
    *,
    cycle_id: str,
    campaign_id: str,
    run_id: str,
    source_commit: str,
    implementation_id: str,
    code_digest: str,
    started_at: str,
    completed_at: str,
    status: str,
    parameters: dict[str, Any],
    inputs: Any,
    environment: dict[str, Any],
    output: Any = None,
    error: dict[str, Any] | None = None,
    claim_ids: list[str] | None = None,
    evidence_refs: list[str] | None = None,
    replay_kind: str = "NONE",
    replay_of: str | None = None,
) -> dict[str, Any]:
    """Build a validated execution record, including failures and timeouts."""
    required = {
        "cycle_id": cycle_id, "campaign_id": campaign_id, "run_id": run_id,
        "source_commit": source_commit, "implementation_id": implementation_id,
        "code_digest": code_digest, "started_at": started_at, "completed_at": completed_at,
    }
    for key, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} is required")
    if status not in STATUSES:
        raise ValueError("status must be COMPLETED, FAILED, or TIMED_OUT")
    if replay_kind not in REPLAY_KINDS:
        raise ValueError("unsupported replay_kind")
    if not isinstance(parameters, dict) or not isinstance(environment, dict):
        raise ValueError("parameters and environment must be objects")
    if status == "COMPLETED" and error is not None:
        raise ValueError("completed execution cannot contain an error")
    if status != "COMPLETED" and not isinstance(error, dict):
        raise ValueError("failed and timed-out executions require an error object")
    if replay_kind == "NONE" and replay_of is not None:
        raise ValueError("replay_of requires a replay classification")
    if replay_kind != "NONE" and not replay_of:
        raise ValueError("replay classification requires replay_of")
    record = {
        "schema": SCHEMA,
        **required,
        "status": status,
        "parameters": parameters,
        "inputs": inputs,
        "input_digest": sha256_digest(inputs),
        "environment": environment,
        "output": output,
        "output_digest": sha256_digest(output) if status == "COMPLETED" else None,
        "error": error,
        "claim_ids": sorted(set(claim_ids or [])),
        "evidence_refs": sorted(set(evidence_refs or [])),
        "replay": {"kind": replay_kind, "replay_of": replay_of},
    }
    # Ensure every field can be serialized before accepting the record.
    sha256_digest(record)
    return record


def verify_execution_envelope(record: dict[str, Any]) -> list[str]:
    """Return integrity/shape errors; does not assess the truth of its contents."""
    errors: list[str] = []
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        return ["unsupported execution envelope schema"]
    for field in ("cycle_id", "campaign_id", "run_id", "source_commit",
                  "implementation_id", "code_digest", "started_at", "completed_at"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            errors.append(f"missing {field}")
    try:
        if record.get("input_digest") != sha256_digest(record.get("inputs")):
            errors.append("input digest mismatch")
        if record.get("status") == "COMPLETED":
            if record.get("output_digest") != sha256_digest(record.get("output")):
                errors.append("output digest mismatch")
        elif record.get("status") not in {"FAILED", "TIMED_OUT"}:
            errors.append("invalid execution status")
        elif not isinstance(record.get("error"), dict):
            errors.append("failure record requires error object")
        if record.get("replay", {}).get("kind") not in REPLAY_KINDS:
            errors.append("invalid replay classification")
        canonical_json(record)
    except (TypeError, ValueError, AttributeError):
        errors.append("record contains non-canonical JSON data")
    return errors


def append_execution(ledger_path: str | Path, record: dict[str, Any]) -> str:
    """Append one record to a hash-chained JSONL ledger; reject duplicate run IDs."""
    errors = verify_execution_envelope(record)
    if errors:
        raise ValueError("invalid execution envelope: " + "; ".join(errors))
    path = Path(ledger_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = verify_ledger(path) if path.exists() else {"valid": True, "records": []}
    if not existing["valid"]:
        raise ValueError("cannot append to invalid ledger: " + "; ".join(existing["errors"]))
    if any(item["record"]["run_id"] == record["run_id"] for item in existing["records"]):
        raise ValueError(f"duplicate run_id: {record['run_id']}")
    previous = existing["records"][-1]["entry_digest"] if existing["records"] else "0" * 64
    entry = {"ledger_schema": LEDGER_SCHEMA, "sequence": len(existing["records"]) + 1,
             "previous_digest": previous, "record": record}
    entry["entry_digest"] = sha256_digest(entry)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(canonical_json(entry) + "\n")
    return entry["entry_digest"]


def verify_ledger(ledger_path: str | Path) -> dict[str, Any]:
    """Verify sequence, hash chain, unique runs, and each embedded record."""
    path = Path(ledger_path)
    errors: list[str] = []
    records: list[dict[str, Any]] = []
    previous = "0" * 64
    seen: set[str] = set()
    if not path.exists():
        return {"valid": False, "records": [], "errors": ["ledger does not exist"]}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            entry = json.loads(line)
            if entry.get("ledger_schema") != LEDGER_SCHEMA:
                raise ValueError("unsupported ledger schema")
            if entry.get("sequence") != line_number:
                raise ValueError("sequence mismatch")
            if entry.get("previous_digest") != previous:
                raise ValueError("previous digest mismatch")
            supplied = entry.get("entry_digest")
            unsigned = {key: value for key, value in entry.items() if key != "entry_digest"}
            if supplied != sha256_digest(unsigned):
                raise ValueError("entry digest mismatch")
            record = entry["record"]
            record_errors = verify_execution_envelope(record)
            if record_errors:
                raise ValueError("; ".join(record_errors))
            if record["run_id"] in seen:
                raise ValueError("duplicate run_id")
            seen.add(record["run_id"])
            records.append(entry)
            previous = supplied
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            errors.append(f"line {line_number}: {exc}")
            break
    return {"valid": not errors, "records": records, "errors": errors,
            "record_count": len(records), "head_digest": previous}
