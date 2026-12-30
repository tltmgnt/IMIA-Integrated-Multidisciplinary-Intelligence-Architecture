"""Deterministic bounded proof-search orchestration; backends remain untrusted.

The caller owns candidate generation and supplies a verifier. This module does
not claim to sandbox either component or to independently verify Lean proofs.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterable, Mapping
from typing import Any


def _digest(value: Any) -> str:
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def bounded_proof_search(
    theorem_digest: str,
    candidates: Iterable[Mapping[str, Any]],
    verifier: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    *,
    max_candidates: int = 100,
) -> dict[str, Any]:
    """Try candidates in backend order and accept only verifier-reported Lean acceptance.

    One look-ahead item is consumed after the budget to distinguish a stream
    that ended exactly at the budget (EXHAUSTED) from one with more candidates
    (LIMIT_REACHED). Candidate generation and verification are trusted only as
    inputs; this function does not independently validate Lean kernel soundness.
    """
    if not isinstance(theorem_digest, str) or len(theorem_digest) != 64:
        raise ValueError("theorem_digest must be a SHA-256 hex digest")
    try:
        int(theorem_digest, 16)
    except ValueError as exc:
        raise ValueError("theorem_digest must be a SHA-256 hex digest") from exc
    if type(max_candidates) is not int or not 1 <= max_candidates <= 10000:
        raise ValueError("max_candidates must be an integer in 1..10000")

    attempted: list[dict[str, Any]] = []
    try:
        iterator = iter(candidates)
    except Exception as exc:  # noqa: BLE001 - iterator construction is an untrusted boundary
        return {
            "schema": "imia.gtp.bounded-search.v1",
            "status": "ERROR",
            "theorem_digest": theorem_digest,
            "attempted": attempted,
            "candidate_count": 0,
            "stream_error_type": type(exc).__name__,
            "claim_promoted": False,
        }
    for index in range(max_candidates):
        try:
            candidate = next(iterator)
        except StopIteration:
            return {
                "schema": "imia.gtp.bounded-search.v1",
                "status": "EXHAUSTED",
                "theorem_digest": theorem_digest,
                "attempted": attempted,
                "candidate_count": len(attempted),
                "claim_promoted": False,
            }
        except Exception as exc:  # noqa: BLE001 - untrusted stream failures become evidence
            return {
                "schema": "imia.gtp.bounded-search.v1",
                "status": "ERROR",
                "theorem_digest": theorem_digest,
                "attempted": attempted,
                "candidate_count": len(attempted),
                "stream_error_type": type(exc).__name__,
                "claim_promoted": False,
            }

        if not isinstance(candidate, Mapping):
            attempted.append({"index": index, "status": "MALFORMED_CANDIDATE"})
            continue
        if candidate.get("theorem_digest") != theorem_digest:
            attempted.append({"index": index, "status": "THEOREM_BINDING_MISMATCH"})
            continue

        try:
            result = verifier(candidate)
        except Exception as exc:  # noqa: BLE001 - verifier failures must be recorded
            attempted.append({
                "index": index,
                "status": "VERIFIER_ERROR",
                "error_type": type(exc).__name__,
            })
            continue
        if not isinstance(result, Mapping):
            attempted.append({"index": index, "status": "MALFORMED_VERIFIER_RESULT"})
            continue

        status = result.get("status")
        artifact = candidate.get("artifact")
        if status == "LEAN_ACCEPTED" and isinstance(artifact, str) and artifact.strip():
            try:
                verifier_result_digest = _digest(dict(result))
            except (TypeError, ValueError):
                attempted.append({
                    "index": index,
                    "status": "UNSERIALIZABLE_VERIFIER_RESULT",
                })
                continue
            attempted.append({
                "index": index,
                "status": "KERNEL_ACCEPTED",
                "artifact_sha256": hashlib.sha256(artifact.encode("utf-8")).hexdigest(),
                "verifier_result_digest": verifier_result_digest,
            })
            return {
                "schema": "imia.gtp.bounded-search.v1",
                "status": "FOUND",
                "theorem_digest": theorem_digest,
                "attempted": attempted,
                "candidate_count": len(attempted),
                "accepted_index": index,
                "artifact": artifact,
                "claim_promoted": False,
            }

        attempted.append({
            "index": index,
            "status": "REJECTED",
            "verifier_status": str(status),
        })

    try:
        next(iterator)
    except StopIteration:
        final_status = "EXHAUSTED"
    except Exception as exc:  # noqa: BLE001 - look-ahead stream failure is not exhaustion
        return {
            "schema": "imia.gtp.bounded-search.v1",
            "status": "ERROR",
            "theorem_digest": theorem_digest,
            "attempted": attempted,
            "candidate_count": len(attempted),
            "stream_error_type": type(exc).__name__,
            "claim_promoted": False,
        }
    else:
        final_status = "LIMIT_REACHED"

    return {
        "schema": "imia.gtp.bounded-search.v1",
        "status": final_status,
        "theorem_digest": theorem_digest,
        "attempted": attempted,
        "candidate_count": len(attempted),
        "claim_promoted": False,
    }
