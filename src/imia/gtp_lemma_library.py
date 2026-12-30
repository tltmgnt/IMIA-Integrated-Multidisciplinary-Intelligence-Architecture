"""Immutable, digest-addressed reusable lemma catalogue (GTP-05)."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from typing import Any


def _canonical(value: Mapping[str, Any]) -> str:
    return json.dumps(
        dict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def _validate_record(record: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise TypeError("catalogue records must be objects")
    required = ("lemma_id", "statement", "domain", "source", "assumptions", "formal_artifact")
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in required):
        raise ValueError("catalogue record is missing required non-empty fields")
    lemma_id = record.get("lemma_id")
    digest = record.get("record_sha256")
    if not isinstance(lemma_id, str) or not lemma_id.strip():
        raise ValueError("catalogue record requires a non-empty lemma_id")
    if not isinstance(digest, str):
        raise TypeError("catalogue record record_sha256 must be a string")
    payload = {key: value for key, value in record.items() if key != "record_sha256"}
    expected = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
    if digest != expected:
        raise ValueError(f"catalogue record digest mismatch: {lemma_id}")
    return dict(record)


def register_lemma(
    records: Iterable[Mapping[str, Any]], lemma: Mapping[str, Any]
) -> tuple[dict[str, Any], ...]:
    """Return a sorted snapshot; reject malformed, tampered, or duplicate records."""
    if not isinstance(lemma, Mapping):
        raise TypeError("lemma must be an object")
    required = ("lemma_id", "statement", "domain", "source", "assumptions", "formal_artifact")
    if any(not isinstance(lemma.get(key), str) or not lemma[key].strip() for key in required):
        raise ValueError(
            "lemma requires non-empty identity, statement, domain, source, "
            "assumptions, and formal_artifact"
        )
    if "record_sha256" in lemma:
        raise ValueError("record_sha256 is reserved for catalogue integrity metadata")

    digest = hashlib.sha256(_canonical(lemma).encode("utf-8")).hexdigest()
    item = {**dict(lemma), "record_sha256": digest}
    by_id: dict[str, dict[str, Any]] = {}
    for old in records:
        validated = _validate_record(old)
        old_id = validated["lemma_id"]
        if old_id in by_id:
            raise ValueError(f"duplicate lemma ID in catalogue: {old_id}")
        by_id[old_id] = validated

    existing = by_id.get(lemma["lemma_id"])
    if existing is not None and existing != item:
        raise ValueError("lemma ID collision: immutable record differs")
    by_id[lemma["lemma_id"]] = item
    return tuple(by_id[key] for key in sorted(by_id))


def retrieve_lemmas(
    records: Iterable[Mapping[str, Any]],
    *,
    domain: str | None = None,
    query_terms: Iterable[str] = (),
    limit: int = 20,
) -> tuple[dict[str, Any], ...]:
    """Deterministic lexical retrieval; validate record digests before ranking."""
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("limit must be in 1..1000")
    terms = tuple(term.casefold() for term in query_terms if isinstance(term, str) and term.strip())
    ranked = []
    seen_ids: set[str] = set()
    for record in records:
        validated = _validate_record(record)
        lemma_id = validated["lemma_id"]
        if lemma_id in seen_ids:
            raise ValueError(f"duplicate lemma ID in catalogue: {lemma_id}")
        seen_ids.add(lemma_id)
        if domain is not None and validated.get("domain") != domain:
            continue
        haystack = " ".join(
            str(validated.get(key, "")) for key in ("statement", "assumptions", "source")
        ).casefold()
        score = sum(haystack.count(term) for term in terms)
        if not terms or score:
            ranked.append((-score, lemma_id, validated))
    return tuple(item for _, _, item in sorted(ranked)[:limit])
