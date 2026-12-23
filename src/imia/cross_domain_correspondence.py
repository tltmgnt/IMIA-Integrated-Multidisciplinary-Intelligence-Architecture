"""Explicit, reviewable cross-domain correspondence proposals.

This module validates researcher-supplied mappings. It does not discover semantic
similarity, establish equivalence, infer causality, or promote scientific claims.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from typing import Any

SCHEMA = "imia.explicit-cross-domain-correspondence.v1"
_REQUIRED_TEXT = (
    "mapping_id", "source_domain", "target_domain", "source_pattern_id",
    "target_pattern_id", "relation", "rationale", "proposer_id",
)
_REQUIRED_LISTS = ("assumptions", "preservation_obligations", "evidence_refs")
_ALLOWED_RELATIONS = {
    "ANALOGY", "STRUCTURAL_CORRESPONDENCE", "CANDIDATE_REDUCTION",
    "INVARIANT_CANDIDATE", "CONTRAST",
}


def canonical_digest(value: Any) -> str:
    """Return a stable digest for JSON-compatible values."""
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def validate_mapping(mapping: Any) -> tuple[str, ...]:
    """Return validation errors; never infer missing mapping semantics."""
    if not isinstance(mapping, dict):
        return ("mapping must be a JSON object",)
    errors: list[str] = []
    for key in _REQUIRED_TEXT:
        if not isinstance(mapping.get(key), str) or not mapping[key].strip():
            errors.append(f"{key} must be a nonempty string")
    for key in _REQUIRED_LISTS:
        value = mapping.get(key)
        if (not isinstance(value, list) or not value
                or any(not isinstance(item, str) or not item.strip() for item in value)):
            errors.append(f"{key} must be a nonempty list of nonempty strings")
    relation = mapping.get("relation")
    if isinstance(relation, str) and relation not in _ALLOWED_RELATIONS:
        errors.append("relation must be one of the supported explicit relation types")
    if (isinstance(mapping.get("source_domain"), str)
            and isinstance(mapping.get("target_domain"), str)
            and mapping["source_domain"].strip()
            and mapping["target_domain"].strip()
            and mapping["source_domain"].strip().casefold()
                == mapping["target_domain"].strip().casefold()):
        errors.append("source_domain and target_domain must be distinct")
    try:
        canonical_digest(mapping)
    except (TypeError, ValueError):
        errors.append("mapping must contain canonical JSON-compatible values")
    return tuple(errors)


def assess_mapping(mapping: Any) -> dict[str, Any]:
    """Assess completeness and preserve the mapping as an unverified proposal."""
    errors = validate_mapping(mapping)
    if errors:
        return {
            "schema": SCHEMA,
            "mapping_id": mapping.get("mapping_id") if isinstance(mapping, dict) else None,
            "status": "BLOCKED",
            "errors": list(errors),
            "mapping_digest": None,
            "equivalence_established": False,
            "theorem_verified": False,
        }
    record = deepcopy(mapping)
    return {
        "schema": SCHEMA,
        "mapping_id": record["mapping_id"],
        "source": {
            "domain": record["source_domain"],
            "pattern_id": record["source_pattern_id"],
        },
        "target": {
            "domain": record["target_domain"],
            "pattern_id": record["target_pattern_id"],
        },
        "relation": record["relation"],
        "rationale": record["rationale"],
        "assumptions": record["assumptions"],
        "preservation_obligations": record["preservation_obligations"],
        "evidence_refs": record["evidence_refs"],
        "proposer_id": record["proposer_id"],
        "status": "PROPOSED",
        "mapping_digest": canonical_digest(record),
        "required_next_steps": [
            "Review source and target definitions with domain experts.",
            "Check every stated assumption against primary evidence.",
            "Discharge each preservation obligation with an explicit argument or counterexample.",
            "Run independent reproduction and adversarial testing.",
            "Formalize the exact claim before any equivalence or reduction status is considered.",
        ],
        "equivalence_established": False,
        "theorem_verified": False,
        "limitations": [
            "The mapping is supplied by a proposer; this module does not discover it.",
            "A matching label or declared relation does not establish semantic equivalence.",
            "Evidence references are identifiers, not authenticated external evidence.",
            "PROPOSED is a workflow status, not a scientific finding.",
        ],
    }


def assess_mapping_set(mappings: Any) -> dict[str, Any]:
    """Assess a set of mappings, rejecting duplicate IDs without merging records."""
    if not isinstance(mappings, list):
        raise TypeError("mappings must be a list")
    seen: set[str] = set()
    results = []
    duplicate_ids = []
    for mapping in mappings:
        result = assess_mapping(mapping)
        mapping_id = result.get("mapping_id")
        if isinstance(mapping_id, str) and mapping_id:
            if mapping_id in seen:
                duplicate_ids.append(mapping_id)
            seen.add(mapping_id)
        results.append(result)
    if duplicate_ids:
        duplicates = sorted(set(duplicate_ids))
        for result in results:
            if result.get("mapping_id") in duplicates:
                result["status"] = "BLOCKED"
                result.setdefault("errors", []).append("mapping_id is duplicated in this set")
    return {
        "schema": SCHEMA,
        "mapping_count": len(results),
        "proposed_count": sum(item["status"] == "PROPOSED" for item in results),
        "blocked_count": sum(item["status"] == "BLOCKED" for item in results),
        "mappings": results,
        "equivalence_established": False,
        "theorem_verified": False,
    }
