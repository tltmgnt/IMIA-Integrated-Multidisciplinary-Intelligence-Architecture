"""Deterministic multi-domain GTP evaluation metrics (GTP-07)."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Any


def evaluate_search_cases(cases: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Summarize labeled search outcomes without conflating timeout and failure."""
    rows = list(cases)
    allowed = {"FOUND", "EXHAUSTED", "LIMIT_REACHED", "ERROR", "NOT_RUN"}
    if any(not isinstance(row, Mapping) for row in rows):
        raise ValueError("each benchmark case must be an object")
    if any(
        not isinstance(row.get("outcome"), str) or row["outcome"] not in allowed
        for row in rows
    ):
        raise ValueError("benchmark case has an unsupported outcome")
    ids = [row.get("case_id") for row in rows]
    if any(not isinstance(x, str) or not x.strip() for x in ids) or len(ids) != len(set(ids)):
        raise ValueError("case_id values must be unique non-empty strings")
    counts = Counter(row["outcome"] for row in rows)
    domains: dict[str, Counter] = {}
    for row in rows:
        domain = row.get("domain", "UNSPECIFIED")
        if not isinstance(domain, str) or not domain.strip():
            domain = "UNSPECIFIED"
        domains.setdefault(domain, Counter())[row["outcome"]] += 1
    total = len(rows)
    return {"schema": "imia.gtp.benchmark.v1", "case_count": total,
            "outcomes": {key: counts[key] for key in sorted(allowed)},
            "found_rate": counts["FOUND"] / total if total else 0.0,
            "domain_outcomes": {domain: {key: counts_[key] for key in sorted(allowed)}
                                for domain, counts_ in sorted(domains.items())},
            "interpretation": (
                "Descriptive benchmark only; FOUND requires separately recorded kernel verification."
            ),
            "claim_promoted": False}
