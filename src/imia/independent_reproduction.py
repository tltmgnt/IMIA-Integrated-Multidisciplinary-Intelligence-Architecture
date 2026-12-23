"""Guarded independent reproduction for persisted IMIA executions.

Independence is operationally declared by a distinct implementation identity
or a distinct environment descriptor. This is provenance classification, not
proof that two implementations are scientifically independent.
"""
from __future__ import annotations

import platform
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .execution_envelope import (
    append_execution,
    canonical_json,
    create_execution_envelope,
    sha256_digest,
    verify_execution_envelope,
    verify_ledger,
)

REPRODUCTION_KINDS = {"INDEPENDENT_IMPLEMENTATION", "INDEPENDENT_ENVIRONMENT"}


def runtime_environment(**overrides: Any) -> dict[str, Any]:
    """Return a reproducible, JSON-compatible description of this runtime."""
    environment = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
    }
    environment.update(overrides)
    return environment


def reproduce_execution(
    primary: dict[str, Any],
    implementation: Callable[[Any], Any],
    *,
    implementation_id: str,
    code_digest: str,
    source_commit: str,
    environment: dict[str, Any],
    ledger_path: str | Path,
    reproduction_kind: str = "INDEPENDENT_IMPLEMENTATION",
) -> dict[str, Any]:
    """Execute an alternate implementation and persist its comparison.

    The callback receives the primary record's exact input object. A successful
    output is compared by canonical JSON equality. Exceptions are persisted as
    FAILED reproduction envelopes and returned, not silently discarded.
    """
    errors = verify_execution_envelope(primary)
    if errors:
        raise ValueError("invalid primary execution: " + "; ".join(errors))
    if primary["status"] != "COMPLETED":
        raise ValueError("only completed primary executions can be reproduced")
    if reproduction_kind not in REPRODUCTION_KINDS:
        raise ValueError("reproduction_kind must declare an independent implementation or environment")
    if not isinstance(environment, dict):
        raise ValueError("environment must be an object")
    if not implementation_id or not code_digest or not source_commit:
        raise ValueError("implementation_id, code_digest, and source_commit are required")

    if reproduction_kind == "INDEPENDENT_IMPLEMENTATION":
        if implementation_id == primary["implementation_id"]:
            raise ValueError("independent implementation must have a distinct implementation_id")
    else:
        if canonical_json(environment) == canonical_json(primary["environment"]):
            raise ValueError("independent environment must differ from the primary environment")

    started = datetime.now(timezone.utc).isoformat()
    run_id = uuid.uuid4().hex
    try:
        output = implementation(primary["inputs"])
        status = "COMPLETED"
        error = None
        comparison = {
            "matches_primary": canonical_json(output) == canonical_json(primary["output"]),
            "primary_output_digest": primary["output_digest"],
            "reproduction_output_digest": sha256_digest(output),
            "comparison": "CANONICAL_JSON_EQUALITY",
        }
        envelope_output = {"reproduction_output": output, "comparison": comparison}
    except Exception as exc:
        status = "FAILED"
        error = {"type": type(exc).__name__, "message": str(exc)}
        comparison = {
            "matches_primary": None,
            "comparison": "NOT_COMPARABLE_EXECUTION_FAILED",
        }
        envelope_output = None

    record = create_execution_envelope(
        cycle_id=primary["cycle_id"],
        campaign_id=primary["campaign_id"],
        run_id=run_id,
        source_commit=source_commit,
        implementation_id=implementation_id,
        code_digest=code_digest,
        started_at=started,
        completed_at=datetime.now(timezone.utc).isoformat(),
        status=status,
        parameters={"reproduction_kind": reproduction_kind},
        inputs=primary["inputs"],
        environment=environment,
        output=envelope_output,
        error=error,
        claim_ids=primary.get("claim_ids", []),
        evidence_refs=primary.get("evidence_refs", []),
        replay_kind=reproduction_kind,
        replay_of=primary["run_id"],
    )
    append_execution(ledger_path, record)
    ledger = verify_ledger(ledger_path)
    if not ledger["valid"]:
        raise RuntimeError("reproduction record appended but ledger verification failed: "
                           + "; ".join(ledger["errors"]))
    return {
        "record": record,
        "comparison": comparison,
        "ledger_valid": ledger["valid"],
        "ledger_record_count": ledger["record_count"],
        "independence_basis": reproduction_kind,
        "scientific_independence_established": False,
    }
