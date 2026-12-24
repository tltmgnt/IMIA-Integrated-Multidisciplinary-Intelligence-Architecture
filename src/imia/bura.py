"""Bounded-to-Unbounded Research Architecture (BURA-Ω).

"Unbounded" means scope can expand beyond the seed problem, not that compute,
time, memory, or action budgets are infinite. Every execution remains bounded.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
from typing import Any

SCHEMA = "imia.bura-omega.v1"
FOUNDATION_STATES = frozenset({
    "DECLARED", "BOUNDED_VALIDATED", "INDEPENDENTLY_REPRODUCED",
})
EXPANSION_STATES = frozenset({
    "PROPOSED", "QUEUED", "RUNNING", "COMPLETED", "FAILED",
    "BLOCKED", "INCONCLUSIVE",
})


def _digest(value: Any) -> str:
    payload = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return sha256(payload).hexdigest()


@dataclass(frozen=True)
class BoundedFoundation:
    foundation_id: str
    domain: str
    seed_problem: str
    scope_statement: str
    assumptions: tuple[str, ...] = ()
    validation_state: str = "DECLARED"
    evidence_refs: tuple[str, ...] = ()
    artifact_digest: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in ("foundation_id", "domain", "seed_problem", "scope_statement"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be non-empty")
        if self.validation_state not in FOUNDATION_STATES:
            errors.append("unsupported foundation validation_state")
        if any(not isinstance(item, str) or not item.strip()
               for item in self.assumptions + self.evidence_refs):
            errors.append("assumptions and evidence_refs must contain non-empty strings")
        if self.artifact_digest and (
            len(self.artifact_digest) != 64
            or any(c not in "0123456789abcdef" for c in self.artifact_digest)
        ):
            errors.append("artifact_digest must be a lowercase SHA-256 hex digest")
        return errors

    def fingerprint(self) -> str:
        return _digest(asdict(self))


@dataclass(frozen=True)
class ResearchFrontierItem:
    item_id: str
    question: str
    scope: str
    relation_to_seed: str
    rationale: str
    estimated_cost: float
    status: str = "PROPOSED"
    parent_item_id: str | None = None

    def validate(self) -> list[str]:
        errors = []
        for name in ("item_id", "question", "scope", "relation_to_seed", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be non-empty")
        if self.status not in EXPANSION_STATES:
            errors.append("unsupported frontier status")
        if (isinstance(self.estimated_cost, bool)
                or not isinstance(self.estimated_cost, (int, float))
                or not math.isfinite(self.estimated_cost)
                or self.estimated_cost < 0):
            errors.append("estimated_cost must be finite and non-negative")
        if self.parent_item_id is not None and not self.parent_item_id.strip():
            errors.append("parent_item_id must be non-empty when supplied")
        return errors


@dataclass(frozen=True)
class BURAPlan:
    foundation: BoundedFoundation
    frontier: tuple[ResearchFrontierItem, ...] = ()
    cycle_budget: float = 10.0
    cycle_limit: int = 10
    schema: str = SCHEMA

    def validate(self) -> list[str]:
        errors = self.foundation.validate()
        if self.schema != SCHEMA:
            errors.append("unsupported BURA schema")
        if (isinstance(self.cycle_budget, bool)
                or not isinstance(self.cycle_budget, (int, float))
                or not math.isfinite(self.cycle_budget) or self.cycle_budget < 0):
            errors.append("cycle_budget must be finite and non-negative")
        if (isinstance(self.cycle_limit, bool) or not isinstance(self.cycle_limit, int)
                or self.cycle_limit < 1):
            errors.append("cycle_limit must be a positive integer")
        ids = [item.item_id for item in self.frontier]
        if len(ids) != len(set(ids)):
            errors.append("frontier item IDs must be unique")
        known = set(ids)
        for item in self.frontier:
            errors.extend(f"{item.item_id}: {error}" for error in item.validate())
            if item.parent_item_id is not None and item.parent_item_id not in known:
                errors.append(f"{item.item_id}: unknown parent item")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "foundation": asdict(self.foundation),
            "foundation_fingerprint": self.foundation.fingerprint(),
            "frontier": [asdict(item) for item in self.frontier],
            "cycle_budget": self.cycle_budget,
            "cycle_limit": self.cycle_limit,
            "scope_policy": "OPEN_ENDED_FINITE_EXECUTION",
            "infinite_computation": False,
            "scientific_truth_established": False,
        }


def add_frontier_item(plan: BURAPlan, item: ResearchFrontierItem) -> BURAPlan:
    errors = plan.validate() + item.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if any(existing.item_id == item.item_id for existing in plan.frontier):
        raise ValueError(f"duplicate frontier item: {item.item_id}")
    if item.parent_item_id is not None and not any(
        existing.item_id == item.parent_item_id for existing in plan.frontier
    ):
        raise ValueError(f"unknown parent frontier item: {item.parent_item_id}")
    revised = BURAPlan(
        foundation=plan.foundation,
        frontier=plan.frontier + (item,),
        cycle_budget=plan.cycle_budget,
        cycle_limit=plan.cycle_limit,
    )
    errors = revised.validate()
    if errors:
        raise ValueError("; ".join(errors))
    return revised


def assess_frontier(plan: BURAPlan) -> dict[str, Any]:
    """Return finite per-cycle work within an open-ended research scope.

    The foundation is retained as a bounded reference point. New questions may
    extend, challenge, or leave the seed scope; they are not automatically accepted.
    Each cycle is limited by both cycle_limit and cycle_budget.
    """
    errors = plan.validate()
    if errors:
        return {
            "schema": SCHEMA, "decision": "INVALID_PLAN", "errors": errors,
            "selected": [], "scientific_truth_established": False,
        }
    candidates = sorted(
        (item for item in plan.frontier if item.status == "PROPOSED"),
        key=lambda item: (-item.estimated_cost, item.item_id),
    )
    selected: list[dict[str, Any]] = []
    remaining = float(plan.cycle_budget)
    for item in candidates:
        if len(selected) >= plan.cycle_limit:
            break
        if item.estimated_cost <= remaining:
            selected.append(asdict(item))
            remaining -= item.estimated_cost
    return {
        "schema": SCHEMA,
        "decision": "READY" if selected else "NO_AFFORDABLE_FRONTIER_ITEMS",
        "foundation_id": plan.foundation.foundation_id,
        "foundation_state": plan.foundation.validation_state,
        "foundation_fingerprint": plan.foundation.fingerprint(),
        "selected": selected,
        "selected_count": len(selected),
        "cycle_limit": plan.cycle_limit,
        "cycle_budget": plan.cycle_budget,
        "unspent_cycle_budget": remaining,
        "unselected_count": len(candidates) - len(selected),
        "scope_policy": "OPEN_ENDED_FINITE_EXECUTION",
        "infinite_computation": False,
        "knowledge_promotion_authorized": False,
        "scientific_truth_established": False,
    }
