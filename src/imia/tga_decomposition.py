"""Evidence-aware recursive gap decomposition coverage for TGA-Ω M2.

This module assesses whether explicitly declared child gaps cover a parent's
obligations. It does not infer decomposition, execute repairs, verify evidence,
or authorize gap closure.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class GapObligation:
    """One independently identifiable obligation of a parent gap."""

    obligation_id: str
    description: str


@dataclass(frozen=True)
class ChildGapCoverage:
    """Explicit parent-to-child coverage declaration."""

    child_gap_id: str
    parent_gap_id: str
    covers: tuple[str, ...]


def assess_decomposition(
    parent_gap_id: str,
    obligations: Sequence[GapObligation],
    children: Sequence[ChildGapCoverage],
) -> dict:
    """Return a fail-closed coverage report for an explicit gap decomposition.

    COMPLETE means every declared parent obligation is covered by exactly one
    declared child. It does not mean a child is resolved or the parent is
    closed. Missing and overlapping coverage remain visible in the report.
    """
    if not isinstance(parent_gap_id, str) or not parent_gap_id.strip():
        raise ValueError("parent_gap_id must be a non-empty string")
    if isinstance(obligations, (str, bytes)) or not isinstance(obligations, Sequence):
        raise ValueError("obligations must be a sequence of GapObligation")
    if isinstance(children, (str, bytes)) or not isinstance(children, Sequence):
        raise ValueError("children must be a sequence of ChildGapCoverage")
    if any(not isinstance(item, GapObligation) for item in obligations):
        raise ValueError("every obligation must be a GapObligation")
    if any(not isinstance(item, ChildGapCoverage) for item in children):
        raise ValueError("every child must be a ChildGapCoverage")

    obligation_ids: set[str] = set()
    for item in obligations:
        if not isinstance(item.obligation_id, str) or not item.obligation_id.strip():
            raise ValueError("obligation IDs must be non-empty strings")
        if not isinstance(item.description, str) or not item.description.strip():
            raise ValueError(f"obligation {item.obligation_id} needs a description")
        if item.obligation_id in obligation_ids:
            raise ValueError(f"duplicate obligation ID: {item.obligation_id}")
        obligation_ids.add(item.obligation_id)

    child_ids: set[str] = set()
    covered_by: dict[str, list[str]] = defaultdict(list)
    for child in children:
        if not isinstance(child.child_gap_id, str) or not child.child_gap_id.strip():
            raise ValueError("child_gap_id must be a non-empty string")
        if child.child_gap_id in child_ids:
            raise ValueError(f"duplicate child gap ID: {child.child_gap_id}")
        child_ids.add(child.child_gap_id)
        if child.parent_gap_id != parent_gap_id:
            raise ValueError(
                f"child {child.child_gap_id} has mismatched parent lineage"
            )
        if not isinstance(child.covers, tuple) or not child.covers:
            raise ValueError(f"child {child.child_gap_id} must declare covered obligations")
        if any(not isinstance(ref, str) or not ref.strip() for ref in child.covers):
            raise ValueError(f"child {child.child_gap_id} has an invalid obligation reference")
        if len(set(child.covers)) != len(child.covers):
            raise ValueError(f"child {child.child_gap_id} repeats an obligation reference")
        for ref in child.covers:
            if ref not in obligation_ids:
                raise ValueError(
                    f"child {child.child_gap_id} references unknown obligation: {ref}"
                )
            covered_by[ref].append(child.child_gap_id)

    uncovered = sorted(item for item in obligation_ids if not covered_by[item])
    overlaps = {
        obligation_id: sorted(child_refs)
        for obligation_id, child_refs in sorted(covered_by.items())
        if len(child_refs) > 1
    }
    coverage = [
        {
            "obligation_id": obligation_id,
            "description": next(
                item.description for item in obligations
                if item.obligation_id == obligation_id
            ),
            "child_gap_ids": sorted(covered_by[obligation_id]),
            "status": (
                "UNCOVERED" if not covered_by[obligation_id]
                else "OVERLAPPED" if len(covered_by[obligation_id]) > 1
                else "COVERED"
            ),
        }
        for obligation_id in sorted(obligation_ids)
    ]

    if not obligations and not children:
        status = "IRREDUCIBLE"
    elif not obligations or uncovered or overlaps:
        status = "INCOMPLETE"
    else:
        status = "DECOMPOSITION_COVERAGE_COMPLETE"

    return {
        "schema": "imia.tga.decomposition-coverage.v1",
        "parent_gap_id": parent_gap_id,
        "status": status,
        "obligation_count": len(obligations),
        "child_gap_count": len(children),
        "covered_obligation_count": sum(
            row["status"] == "COVERED" for row in coverage
        ),
        "uncovered_obligation_ids": uncovered,
        "overlapping_obligations": overlaps,
        "coverage": coverage,
        "closure": "NOT_AUTHORIZED",
        "execution": "NOT_AUTHORIZED",
        "assurance": {
            "child_resolution": "NOT_ASSESSED",
            "evidence_authenticity": "NOT_ASSESSED",
            "independent_verification": "NOT_PERFORMED",
            "tect_x_acceptance": "NOT_REQUESTED",
        },
        "interpretation": (
            "Coverage completeness accounts only for explicit parent obligations "
            "and caller-declared child mappings. It does not establish that child "
            "gaps are valid, resolved, independently verified, or safe to close."
        ),
    }
