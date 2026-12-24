"""Independent reference execution and adversarial evidence checks for W9.4.

This module compares a candidate result with a separately supplied reference
runner. It does not establish that the runner was independently authored:
that claim remains an externally reviewed attestation. No theorem claim is
promoted by a matching bounded computation.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from typing import Any

from .domain_model import VERIFICATION_SCHEMA, validate_independent_verification


def canonical_json(value: Any) -> bytes:
    """Stable JSON encoding for reproducible evidence digests."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_json(value: Any) -> str:
    """SHA-256 of canonical JSON data."""
    return hashlib.sha256(canonical_json(value)).hexdigest()


def execute_reference_verification(
    *,
    problem_id: str,
    frozen_input: Mapping[str, Any],
    candidate_output: Any,
    reference_runner: Callable[[Mapping[str, Any]], Any],
    candidate_implementation_id: str,
    verifier_implementation_id: str,
    separate_authoring_attested: bool,
    comparison_method: str = "canonical-json-sha256",
) -> dict[str, Any]:
    """Run an independently supplied reference function and validate its record.

    The reference function is deliberately injected; this module never imports
    or calls the candidate implementation. Callers must freeze inputs and
    provide evidence that the reference was separately authored and executed.
    """
    if not callable(reference_runner):
        raise TypeError("reference_runner must be a callable reference implementation")
    if not isinstance(frozen_input, Mapping):
        raise TypeError("frozen_input must be a mapping")
    reference_output = reference_runner(dict(frozen_input))
    candidate_digest = sha256_json(candidate_output)
    reference_digest = sha256_json(reference_output)
    outcome = "MATCH" if candidate_digest == reference_digest else "MISMATCH"
    record = {
        "schema": VERIFICATION_SCHEMA,
        "problem_id": problem_id,
        "verification_mode": "INDEPENDENT_IMPLEMENTATION",
        "candidate_implementation_id": candidate_implementation_id,
        "verifier_implementation_id": verifier_implementation_id,
        "frozen_input_sha256": sha256_json(dict(frozen_input)),
        "candidate_output_sha256": candidate_digest,
        "verifier_output_sha256": reference_digest,
        "separate_authoring_attested": separate_authoring_attested,
        "comparison_method": comparison_method,
        "outcome": outcome,
        "claim_promotion": False,
    }
    validation = validate_independent_verification(record)
    return {
        "record": record,
        "validation": validation,
        "reference_output": reference_output,
        "assurance_class": "BOUNDED_OUTPUT_MATCH" if validation["valid"] and outcome == "MATCH"
            else "BOUNDED_OUTPUT_MISMATCH" if validation["valid"] else "NOT_INDEPENDENT",
        "theorem_verified": False,
        "claim_promotion": False,
        "limitations": [
            "A matching output establishes agreement only for this frozen input and bounded execution.",
            "Separate authoring and execution are self-attested and require external review.",
            "This result does not establish mathematical correctness or theorem verification.",
        ],
    }


def adversarial_record_mutations(record: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Return isolated evidence-record mutations for negative testing."""
    mutations: dict[str, dict[str, Any]] = {}
    for name, field, value in (
        ("same_implementation", "verifier_implementation_id", record.get("candidate_implementation_id")),
        ("unattested_authoring", "separate_authoring_attested", False),
        ("wrong_schema", "schema", "imia.independent-verification/0.0"),
        ("malformed_input_digest", "frozen_input_sha256", "not-a-sha256"),
        ("tampered_candidate_digest", "candidate_output_sha256", "0" * 64),
        # The base fixture is MATCH, so MISMATCH is the contradictory outcome.
        ("contradictory_mismatch", "outcome", "MISMATCH"),
        ("unsupported_mode", "verification_mode", "SAME_RUNTIME_REPLAY"),
    ):
        mutated = dict(record)
        mutated[field] = value
        mutations[name] = mutated
    return mutations
