"""Frozen-input reference execution and comparison for bounded IMIA campaigns.

This harness records reproducible comparisons. It does not establish that two
implementations were independently authored or that either is mathematically
correct; those remain external review questions.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from collections.abc import Callable, Mapping
from typing import Any

FROZEN_CASE_SCHEMA = "imia.frozen-reference-case/1.0"
REFERENCE_RECEIPT_SCHEMA = "imia.reference-comparison/1.0"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize JSON data deterministically; reject NaN and non-JSON objects."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_json(value: Any) -> str:
    """Return the SHA-256 digest of canonical JSON data."""
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def create_frozen_case(
    *,
    case_id: str,
    problem_id: str,
    contract_version: str,
    inputs: Mapping[str, Any],
) -> dict[str, Any]:
    """Create a content-addressed input fixture for repeated executions."""
    for name, value in (
        ("case_id", case_id),
        ("problem_id", problem_id),
        ("contract_version", contract_version),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if not isinstance(inputs, Mapping):
        raise TypeError("inputs must be a mapping")
    frozen_inputs = copy.deepcopy(dict(inputs))
    digest = sha256_json(frozen_inputs)
    return {
        "schema": FROZEN_CASE_SCHEMA,
        "case_id": case_id,
        "problem_id": problem_id,
        "contract_version": contract_version,
        "inputs": frozen_inputs,
        "inputs_sha256": digest,
    }


def validate_frozen_case(case: Mapping[str, Any]) -> list[str]:
    """Check the envelope and recompute the frozen-input digest."""
    errors: list[str] = []
    if case.get("schema") != FROZEN_CASE_SCHEMA:
        errors.append("unsupported frozen-case schema")
    for name in ("case_id", "problem_id", "contract_version"):
        value = case.get(name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{name} must be a non-empty string")
    if not isinstance(case.get("inputs"), Mapping):
        errors.append("inputs must be an object")
    else:
        try:
            expected = sha256_json(case["inputs"])
            if case.get("inputs_sha256") != expected:
                errors.append("frozen input digest mismatch")
        except (TypeError, ValueError):
            errors.append("inputs are not canonical JSON data")
    return errors


def _implementation_errors(
    *,
    implementation_id: str,
    author_identity: str,
    source_sha256: str,
    label: str,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(implementation_id, str) or not implementation_id.strip():
        errors.append(f"{label} implementation_id is required")
    if not isinstance(author_identity, str) or not author_identity.strip():
        errors.append(f"{label} author_identity is required")
    if not isinstance(source_sha256, str) or not _SHA256.fullmatch(source_sha256):
        errors.append(f"{label} source_sha256 must be 64 lowercase hex characters")
    return errors


def compare_reference_implementations(
    case: Mapping[str, Any],
    *,
    candidate_runner: Callable[[dict[str, Any]], Any],
    reference_runner: Callable[[dict[str, Any]], Any],
    candidate_implementation_id: str,
    reference_implementation_id: str,
    candidate_author_identity: str,
    reference_author_identity: str,
    candidate_source_sha256: str,
    reference_source_sha256: str,
) -> dict[str, Any]:
    """Execute both implementations on identical frozen inputs and compare outputs.

    Runner exceptions or non-JSON outputs yield INCONCLUSIVE. A MATCH is only
    agreement for this frozen case, not proof of general correctness.
    """
    errors = validate_frozen_case(case)
    errors.extend(_implementation_errors(
        implementation_id=candidate_implementation_id,
        author_identity=candidate_author_identity,
        source_sha256=candidate_source_sha256,
        label="candidate",
    ))
    errors.extend(_implementation_errors(
        implementation_id=reference_implementation_id,
        author_identity=reference_author_identity,
        source_sha256=reference_source_sha256,
        label="reference",
    ))
    if candidate_implementation_id == reference_implementation_id:
        errors.append("candidate and reference implementation IDs must differ")
    if candidate_author_identity == reference_author_identity:
        errors.append("candidate and reference author identities must differ")
    if candidate_source_sha256 == reference_source_sha256:
        errors.append("candidate and reference source digests must differ")
    if errors:
        return {
            "schema": REFERENCE_RECEIPT_SCHEMA,
            "valid": False,
            "outcome": "INCONCLUSIVE",
            "errors": errors,
            "claim_promotion": False,
            "requires_external_independence_review": True,
        }

    try:
        candidate_input = copy.deepcopy(dict(case["inputs"]))
        reference_input = copy.deepcopy(dict(case["inputs"]))
        candidate_output = candidate_runner(candidate_input)
        reference_output = reference_runner(reference_input)
        candidate_output_bytes = canonical_json_bytes(candidate_output)
        reference_output_bytes = canonical_json_bytes(reference_output)
    except Exception as exc:  # runner failures are evidence, not process crashes
        return {
            "schema": REFERENCE_RECEIPT_SCHEMA,
            "valid": True,
            "outcome": "INCONCLUSIVE",
            "inputs_sha256": case["inputs_sha256"],
            "candidate_implementation_id": candidate_implementation_id,
            "reference_implementation_id": reference_implementation_id,
            "error_type": type(exc).__name__,
            "claim_promotion": False,
            "requires_external_independence_review": True,
        }

    candidate_digest = hashlib.sha256(candidate_output_bytes).hexdigest()
    reference_digest = hashlib.sha256(reference_output_bytes).hexdigest()
    matched = candidate_output_bytes == reference_output_bytes
    return {
        "schema": REFERENCE_RECEIPT_SCHEMA,
        "valid": True,
        "outcome": "MATCH" if matched else "MISMATCH",
        "inputs_sha256": case["inputs_sha256"],
        "candidate_output_sha256": candidate_digest,
        "reference_output_sha256": reference_digest,
        "candidate_implementation_id": candidate_implementation_id,
        "reference_implementation_id": reference_implementation_id,
        "candidate_author_identity": candidate_author_identity,
        "reference_author_identity": reference_author_identity,
        "candidate_source_sha256": candidate_source_sha256,
        "reference_source_sha256": reference_source_sha256,
        "claim_promotion": False,
        "requires_external_independence_review": True,
    }
