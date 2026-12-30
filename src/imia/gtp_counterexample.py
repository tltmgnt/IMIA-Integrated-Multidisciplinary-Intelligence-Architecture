"""Finite counterexample adapter for GTP-04.

Finite results are scoped to the exact supplied domains and predicates; no
finite pass is promoted to a universal theorem.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from typing import Any

from imia.finite_lemma_check import check_finite


def search_counterexample(
    theorem_digest: str,
    domains: Sequence[Sequence[Any]],
    hypothesis: Callable[..., bool],
    conclusion: Callable[..., bool],
    *,
    limit: int = 10000,
) -> dict[str, Any]:
    if not isinstance(theorem_digest, str) or len(theorem_digest) != 64:
        raise ValueError("theorem_digest must be a SHA-256 hex digest")
    try:
        int(theorem_digest, 16)
    except ValueError as exc:
        raise ValueError("theorem_digest must be a SHA-256 hex digest") from exc
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")
    result = check_finite(domains, hypothesis, conclusion, limit=limit)
    payload = {
        "schema": "imia.gtp.finite-counterexample.v1",
        "theorem_digest": theorem_digest,
        "status": result.status,
        "checked": result.checked,
        "applicable": result.applicable,
        "counterexample": (
            list(result.counterexample) if result.counterexample is not None else None
        ),
        "scope": "EXPLICIT_FINITE_DOMAINS_ONLY",
        "universal_proof": False,
        "claim_promoted": False,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    payload["record_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload
