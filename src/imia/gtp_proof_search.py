"""Deterministic bounded proof-search orchestration; backends remain untrusted.

A candidate is accepted only when the supplied verifier returns LEAN_ACCEPTED.
Search exhaustion or a budget limit is never a proof result.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterable, Mapping
from typing import Any


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                     allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def bounded_proof_search(
    theorem_digest: str,
    candidates: Iterable[Mapping[str, Any]],
    verifier: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    *,
    max_candidates: int = 100,
) -> dict[str, Any]:
    """Try candidates in backend order and accept only kernel-accepted artifacts."""
    if not isinstance(theorem_digest, str) or len(theorem_digest) != 64:
        raise ValueError("theorem_digest must be a SHA-256 hex digest")
    try:
        int(theorem_digest, 16)
    except ValueError as exc:
        raise ValueError("theorem_digest must be a SHA-256 hex digest") from exc
    if type(max_candidates) is not int or not 1 <= max_candidates <= 10000:
        raise ValueError("max_candidates must be an integer in 1..10000")
    attempted: list[dict[str, Any]] = []
    iterator = iter(candidates)
    for index in range(max_candidates):
        try:
            candidate = next(iterator)
        except StopIteration:
            return {"schema": "imia.gtp.bounded-search.v1", "status": "EXHAUSTED",
                    "theorem_digest": theorem_digest, "attempted": attempted,
                    "candidate_count": len(attempted), "claim_promoted": False}
        if not isinstance(candidate, Mapping):
            attempted.append({"index": index, "status": "MALFORMED_CANDIDATE"})
            continue
        if candidate.get("theorem_digest") != theorem_digest:
            attempted.append({"index": index, "status": "THEOREM_BINDING_MISMATCH"})
            continue
        try:
            result = verifier(candidate)
        except Exception as exc:  # backend failure is recorded, not promoted
            attempted.append({"index": index, "status": "VERIFIER_ERROR",
                              "error_type": type(exc).__name__})
            continue
        if not isinstance(result, Mapping):
            attempted.append({"index": index, "status": "MALFORMED_VERIFIER_RESULT"})
            continue
        status = result.get("status")
        artifact = candidate.get("artifact")
        if status == "LEAN_ACCEPTED" and isinstance(artifact, str) and artifact.strip():
            record = {"index": index, "status": "KERNEL_ACCEPTED",
                      "artifact_sha256": hashlib.sha256(artifact.encode("utf-8")).hexdigest(),
                      "verifier_result_digest": _digest(dict(result))}
            attempted.append(record)
            return {"schema": "imia.gtp.bounded-search.v1", "status": "FOUND",
                    "theorem_digest": theorem_digest, "attempted": attempted,
                    "candidate_count": len(attempted), "accepted_index": index,
                    "artifact": artifact, "claim_promoted": False}
        attempted.append({"index": index, "status": "REJECTED",
                          "verifier_status": str(status)})
    try:
        next(iterator)
    except StopIteration:
        final_status = "EXHAUSTED"
    else:
        final_status = "LIMIT_REACHED"
    return {"schema": "imia.gtp.bounded-search.v1", "status": final_status,
            "theorem_digest": theorem_digest, "attempted": attempted,
            "candidate_count": len(attempted), "claim_promoted": False}
