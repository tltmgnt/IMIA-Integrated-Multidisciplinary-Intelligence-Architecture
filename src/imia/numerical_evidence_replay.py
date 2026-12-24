"""Replay finite-resolution snapshots against content-addressed M71 receipts.

A replay match is a same-harness execution result, not an independent
reproduction, correctness proof, or convergence/error-bound certificate.
"""
from __future__ import annotations

import copy
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .numerical_evidence_receipts import REFINEMENT_RECEIPT_SCHEMA
from .reference_verification import sha256_json

REPLAY_RECEIPT_SCHEMA = "imia.refinement-replay/1.0"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def replay_refinement_evidence(
    receipt: Mapping[str, Any],
    *,
    input_snapshots: Sequence[Any],
    runner: Callable[[Any], Any],
    runner_id: str,
    runner_source_sha256: str,
    runtime_id: str,
) -> dict[str, Any]:
    """Re-execute supplied frozen inputs and compare outputs with an M71 receipt.

    The caller must provide the original input snapshots. Each is checked
    against its recorded digest before it is passed as a deep copy to runner.
    Exceptions, invalid envelopes, input drift, and non-JSON outputs fail
    closed. No result promotes a claim.
    """
    errors: list[str] = []
    if not isinstance(receipt, Mapping):
        errors.append("receipt must be an object")
        executions: list[Any] = []
    else:
        executions = receipt.get("executions", [])
        if receipt.get("schema") != REFINEMENT_RECEIPT_SCHEMA:
            errors.append("unsupported refinement receipt schema")
        if receipt.get("evidence_class") != "FINITE_RESOLUTION_DIAGNOSTIC":
            errors.append("receipt evidence_class is not finite-resolution diagnostic")
        if receipt.get("convergence_claim") is not False:
            errors.append("receipt must explicitly deny a convergence claim")
        if receipt.get("error_bound") is not None:
            errors.append("receipt error_bound must be null")
        if receipt.get("claim_promotion") is not False:
            errors.append("receipt must explicitly deny claim promotion")
        if not isinstance(executions, list) or len(executions) < 2:
            errors.append("receipt must contain at least two executions")
            executions = []
    for name, value in (("runner_id", runner_id), ("runtime_id", runtime_id)):
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{name} must be a non-empty string")
    if not isinstance(runner_source_sha256, str) or not _SHA256.fullmatch(runner_source_sha256):
        errors.append("runner_source_sha256 must be 64 lowercase hex characters")
    if not callable(runner):
        errors.append("runner must be callable")
    if len(input_snapshots) != len(executions):
        errors.append("input snapshot count must match receipt executions")

    if not errors:
        for index, execution in enumerate(executions):
            if not isinstance(execution, Mapping):
                errors.append(f"execution {index} must be an object")
                continue
            if not isinstance(execution.get("resolution"), str) or not execution["resolution"].strip():
                errors.append(f"execution {index} has invalid resolution label")
            for field in ("inputs_sha256", "outputs_sha256"):
                digest = execution.get(field)
                if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                    errors.append(f"execution {index} has invalid {field}")
    if errors:
        return {
            "schema": REPLAY_RECEIPT_SCHEMA,
            "valid": False,
            "outcome": "INCONCLUSIVE",
            "errors": errors,
            "claim_promotion": False,
            "evidence_class": "SAME_HARNESS_REPLAY",
            "independent_reproduction": False,
            "requires_external_independence_review": True,
        }

    rows: list[dict[str, Any]] = []
    for index, (execution, frozen_input) in enumerate(zip(executions, input_snapshots)):
        try:
            actual_input_digest = sha256_json(frozen_input)
        except (TypeError, ValueError):
            rows.append({
                "resolution": execution["resolution"],
                "outcome": "INCONCLUSIVE",
                "error_type": "InvalidInputSnapshot",
            })
            continue
        if actual_input_digest != execution["inputs_sha256"]:
            rows.append({
                "resolution": execution["resolution"],
                "outcome": "INCONCLUSIVE",
                "expected_input_sha256": execution["inputs_sha256"],
                "actual_input_sha256": actual_input_digest,
                "error_type": "InputDigestMismatch",
            })
            continue
        try:
            output = runner(copy.deepcopy(frozen_input))
            actual_output_digest = sha256_json(output)
        except Exception as exc:
            rows.append({
                "resolution": execution["resolution"],
                "outcome": "INCONCLUSIVE",
                "error_type": type(exc).__name__,
            })
            continue
        matched = actual_output_digest == execution["outputs_sha256"]
        rows.append({
            "resolution": execution["resolution"],
            "outcome": "REPLAY_MATCH" if matched else "REPLAY_MISMATCH",
            "expected_output_sha256": execution["outputs_sha256"],
            "actual_output_sha256": actual_output_digest,
        })

    outcomes = {row["outcome"] for row in rows}
    if "REPLAY_MISMATCH" in outcomes:
        overall = "REPLAY_MISMATCH"
    elif "INCONCLUSIVE" in outcomes or len(rows) != len(executions):
        overall = "INCONCLUSIVE"
    else:
        overall = "REPLAY_MATCH"
    return {
        "schema": REPLAY_RECEIPT_SCHEMA,
        "valid": True,
        "outcome": overall,
        "runner_id": runner_id,
        "runner_source_sha256": runner_source_sha256,
        "runtime_id": runtime_id,
        "problem_id": receipt["problem_id"],
        "method_id": receipt["method_id"],
        "execution_results": rows,
        "evidence_class": "SAME_HARNESS_REPLAY",
        "independent_reproduction": False,
        "claim_promotion": False,
        "convergence_claim": False,
        "error_bound": None,
        "requires_external_independence_review": True,
        "limitations": [
            "A replay match means output hashes matched for these supplied frozen inputs only.",
            "Runner and runtime identifiers are caller-supplied metadata, not authenticated attestations.",
            "This replay does not establish independent authorship, numerical stability, correctness, or theorem truth.",
            "Finite-resolution replay does not establish convergence or an error bound.",
        ],
    }
