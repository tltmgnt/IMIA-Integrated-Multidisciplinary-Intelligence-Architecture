"""Small immutable, digest-addressed reusable lemma catalogue (GTP-05)."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from typing import Any


def _canonical(value: Mapping[str, Any]) -> str:
    return json.dumps(dict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def register_lemma(records: Iterable[Mapping[str, Any]], lemma: Mapping[str, Any]) -> tuple[dict[str, Any], ...]:
    """Return a sorted catalogue snapshot; duplicate IDs with changed content fail."""
    required = ("lemma_id", "statement", "domain", "source", "assumptions", "formal_artifact")
    if any(not isinstance(lemma.get(k), str) or not lemma[k].strip() for k in required):
        raise ValueError("lemma requires non-empty identity, statement, domain, source, assumptions, and formal_artifact")
    digest = hashlib.sha256(_canonical(lemma).encode("utf-8")).hexdigest()
    item = {**dict(lemma), "record_sha256": digest}
    by_id: dict[str, dict[str, Any]] = {}
    for old in records:
        if not isinstance(old, Mapping) or not isinstance(old.get("lemma_id"), str):
            raise ValueError("catalogue contains malformed record")
        by_id[old["lemma_id"]] = dict(old)
    existing = by_id.get(lemma["lemma_id"])
    if existing is not None and existing != item:
        raise ValueError("lemma ID collision: immutable record differs")
    by_id[lemma["lemma_id"]] = item
    return tuple(by_id[key] for key in sorted(by_id))


def retrieve_lemmas(
    records: Iterable[Mapping[str, Any]], *, domain: str | None = None,
    query_terms: Iterable[str] = (), limit: int = 20,
) -> tuple[dict[str, Any], ...]:
    """Deterministic lexical retrieval; results are leads, not proof dependencies."""
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("limit must be in 1..1000")
    terms = tuple(term.casefold() for term in query_terms if isinstance(term, str) and term.strip())
    ranked = []
    for record in records:
        if not isinstance(record, Mapping):
            continue
        if domain is not None and record.get("domain") != domain:
            continue
        haystack = " ".join(str(record.get(k, "")) for k in ("statement", "assumptions", "source")).casefold()
        score = sum(haystack.count(term) for term in terms)
        if not terms or score:
            ranked.append((-score, str(record.get("lemma_id", "")), dict(record)))
    return tuple(item for _, _, item in sorted(ranked)[:limit])
