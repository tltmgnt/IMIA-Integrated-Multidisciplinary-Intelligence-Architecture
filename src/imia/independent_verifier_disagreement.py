"""Fail-closed adjudication of independent verifier result disagreements.

This module compares caller-supplied, provenance-bearing records. It does not
run verifiers, authenticate their identities, or establish the correctness of
either result.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

SCHEMA = "imia.independent-verifier-comparison.v1"
VERDICTS = {"ACCEPT", "REJECT", "INCONCLUSIVE"}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40,64}$")


def _valid_record(record: Any) -> bool:
    if not isinstance(record, Mapping):
        return False
    required_text = (
        "verifier_id", "implementation_id", "version", "input_sha256",
        "result_sha256", "run_id", "commit_sha",
    )
    if any(not isinstance(record.get(key), str) or not record[key].strip()
           for key in required_text):
        return False
    try:
        json.dumps(dict(record), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError):
        return False
    return (
        isinstance(record.get("verdict"), str)
        and record.get("verdict") in VERDICTS
        and bool(_SHA256.fullmatch(record["input_sha256"]))
        and bool(_SHA256.fullmatch(record["result_sha256"]))
        and bool(_COMMIT.fullmatch(record["commit_sha"]))
    )


def _digest_record(record: Mapping[str, Any]) -> str | None:
    try:
        encoded = json.dumps(dict(record), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def compare_independent_verifier_results(
    left: Mapping[str, Any], right: Mapping[str, Any]
) -> dict[str, Any]:
    """Compare two records without discarding either verifier's evidence."""
    if not _valid_record(left) or not _valid_record(right):
        return _report(
            "INVALID_EVIDENCE_RECORD", "BLOCKED", left, right,
            "Each result must contain valid verdict, input/result digests, verifier identity, version, run, and commit provenance.",
        )

    left_copy, right_copy = dict(left), dict(right)
    if left_copy["input_sha256"] != right_copy["input_sha256"]:
        return _report(
            "INCOMPARABLE_INPUTS", "BLOCKED", left_copy, right_copy,
            "Verifier records refer to different input bytes; do not compare their verdicts.",
        )

    if (
        left_copy["verifier_id"] == right_copy["verifier_id"]
        or left_copy["implementation_id"] == right_copy["implementation_id"]
    ):
        return _report(
            "INDEPENDENCE_NOT_ESTABLISHED", "BLOCKED", left_copy, right_copy,
            "Distinct verifier and implementation identities are required; identity authenticity is not checked here.",
        )

    if left_copy["verdict"] != right_copy["verdict"]:
        return _report(
            "VERIFIER_DISAGREEMENT", "QUARANTINE_ESCALATE", left_copy, right_copy,
            "Conflicting verifier verdicts: preserve both records, quarantine the claim, minimize the input, and escalate for independent adjudication.",
        )

    return _report(
        "VERIFIER_AGREEMENT", "REVIEW_REQUIRED", left_copy, right_copy,
        "Verdicts agree for the same input, but this comparison does not authenticate provenance or establish correctness.",
    )


def _report(
    classification: str,
    disposition: str,
    left: Mapping[str, Any] | None,
    right: Mapping[str, Any] | None,
    rationale: str,
) -> dict[str, Any]:
    left_record = dict(left) if isinstance(left, Mapping) else None
    right_record = dict(right) if isinstance(right, Mapping) else None
    return {
        "schema": SCHEMA,
        "classification": classification,
        "disposition": disposition,
        "input_sha256": (
            left_record.get("input_sha256")
            if left_record and right_record
            and left_record.get("input_sha256") == right_record.get("input_sha256")
            else None
        ),
        "verifier_records": [
            {
                "record": left_record,
                "record_sha256": _digest_record(left_record) if left_record else None,
            },
            {
                "record": right_record,
                "record_sha256": _digest_record(right_record) if right_record else None,
            },
        ],
        "rationale": rationale,
        "evidence_authenticated": False,
        "verifier_independence_authenticated": False,
        "claim_correctness_established": False,
        "majority_vote_used": False,
    }
