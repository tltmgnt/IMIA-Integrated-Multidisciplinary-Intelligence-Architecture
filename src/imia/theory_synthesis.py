"""Conflict-preserving synthesis over immutable scientific-memory records.

This module organizes competing theory records and caller-declared relations.
It does not infer contradiction, resolve disputes, rank truth, or mutate memory.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import Any, Mapping, Sequence

from imia.scientific_memory import ScientificMemory

RELATIONS = {"CONTRADICTS", "COMPATIBLE", "UNRESOLVED"}
RESULT_SCHEMA = "imia.competing-theory-synthesis.v1"


def synthesize_competing_theories(
    memory: ScientificMemory,
    theory_record_ids: Sequence[str],
    *,
    relations: Sequence[Mapping[str, str]] = (),
) -> dict[str, Any]:
    """Return a deterministic, non-destructive view of selected theory records.

    Relations are explicit caller-supplied judgments. Every selected record is
    retained, including superseded theories and theories with contradictory
    evidence. No relation is inferred from text or overlapping evidence refs.
    Shared evidence means a reference cited by at least two selected theories.
    """
    if not isinstance(memory, ScientificMemory):
        raise TypeError("memory must be ScientificMemory")
    if isinstance(theory_record_ids, (str, bytes)) or not isinstance(
        theory_record_ids, Sequence
    ):
        raise ValueError("theory_record_ids must be a sequence of record IDs")
    if not theory_record_ids:
        raise ValueError("at least one theory record is required")
    if any(not isinstance(item, str) or not item.strip() for item in theory_record_ids):
        raise ValueError("theory record IDs must be non-empty strings")
    if len(set(theory_record_ids)) != len(theory_record_ids):
        raise ValueError("theory record IDs must be unique")

    records = memory.records()
    by_id = {item["record_id"]: item for item in records}
    missing = set(theory_record_ids) - set(by_id)
    if missing:
        raise ValueError(f"unknown theory record IDs: {sorted(missing)}")
    selected = [by_id[item] for item in theory_record_ids]
    invalid = [
        item["record_id"] for item in selected
        if item["record_type"] not in {"HYPOTHESIS", "THEORY_REVISION"}
    ]
    if invalid:
        raise ValueError(
            f"selected records are not hypotheses or theory revisions: {invalid}"
        )

    selected_ids = set(theory_record_ids)
    normalized_relations: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for relation in relations:
        if not isinstance(relation, Mapping) or set(relation) != {
            "source_id", "target_id", "relation"
        }:
            raise ValueError(
                "each relation requires exactly source_id, target_id and relation"
            )
        source, target, kind = (
            relation["source_id"], relation["target_id"], relation["relation"]
        )
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (source, target, kind)
        ):
            raise ValueError(
                "relation endpoints and relation type must be non-empty strings"
            )
        if source not in selected_ids or target not in selected_ids or source == target:
            raise ValueError("relation endpoints must be distinct selected theory IDs")
        if kind not in RELATIONS:
            raise ValueError(f"unsupported theory relation: {kind}")
        pair = (source, target)
        if pair in seen_pairs:
            raise ValueError(f"duplicate relation pair: {pair}")
        seen_pairs.add(pair)
        normalized_relations.append({
            "source_id": source, "target_id": target, "relation": kind
        })

    evidence_by_theory = {
        item["record_id"]: sorted(set(item["evidence_refs"]))
        for item in selected
    }
    evidence_counts = Counter(
        evidence_ref
        for evidence_refs in evidence_by_theory.values()
        for evidence_ref in evidence_refs
    )
    shared_evidence = sorted(
        evidence_ref for evidence_ref, theory_count in evidence_counts.items()
        if theory_count >= 2
    )
    return {
        "schema": RESULT_SCHEMA,
        "session_id": memory.session_id,
        "theories": [deepcopy(item) for item in selected],
        "theory_count": len(selected),
        "relations": normalized_relations,
        "evidence_refs_by_theory": evidence_by_theory,
        "shared_evidence_refs": shared_evidence,
        "preserved_record_ids": list(theory_record_ids),
        "records_mutated": False,
        "contradictions_inferred": False,
        "scientific_truth_established": False,
        "claim_status_changed": False,
    }
