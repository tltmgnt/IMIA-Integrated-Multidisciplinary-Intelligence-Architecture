"""Create review-gated formalization task specifications from REMETHEON intake.

This module emits planning metadata only. It does not generate Lean source,
assert theorem truth, run a kernel, or change claim/proof status.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

INTAKE_SCHEMA = "imia.remetheon.intake.v1"
PLAN_SCHEMA = "imia.formalization.plan.v1"


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 12_000:
        raise ValueError(f"{field} must be a nonempty string of at most 12000 characters")
    return value.strip()


def _task_id(track: str, claim_id: str, route_id: str) -> str:
    raw = "|".join((track, claim_id, route_id))
    slug = re.sub(r"[^a-zA-Z0-9_.-]+", "-", raw).strip("-")[:64] or "candidate"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return f"formalization:{slug}:{digest}"


def build_formalization_plan(intake: Any) -> dict[str, Any]:
    """Map unverified intake candidates into human-reviewable formalization tasks."""
    if type(intake) is not dict or intake.get("schema") != INTAKE_SCHEMA:
        raise ValueError("unsupported IMIA REMETHEON intake schema")
    if intake.get("proof_registry_mutated") is not False:
        raise ValueError("intake must not have mutated the proof registry")
    if intake.get("formal_verification_performed") is not False:
        raise ValueError("intake must not claim formal verification")
    if intake.get("claims_promoted") is not False:
        raise ValueError("intake must not promote claims")
    packets = intake.get("packets")
    if type(packets) is not list or not packets:
        raise ValueError("intake must contain at least one candidate packet")

    tasks = []
    seen: set[str] = set()
    for index, packet in enumerate(packets):
        if type(packet) is not dict:
            raise ValueError(f"packet {index} must be an object")
        claim = packet.get("claim")
        context = packet.get("research_context")
        acceptance = packet.get("acceptance")
        if any(type(item) is not dict for item in (claim, context, acceptance)):
            raise ValueError(f"packet {index} is missing claim, context, or acceptance")
        if claim.get("status") != "PROPOSED":
            raise ValueError("only PROPOSED claims can enter this planning stage")
        if acceptance.get("formal_check_status") != "FORMAL_CHECK_NOT_RUN":
            raise ValueError("candidate must remain formally unchecked")
        if acceptance.get("automatic_promotion") is not False:
            raise ValueError("automatic promotion must remain disabled")
        if acceptance.get("millennium_problem_solved") is not False:
            raise ValueError("intake cannot assert a Millennium solution")

        track = _required_text(packet.get("track"), "track")
        claim_id = _required_text(claim.get("id"), "claim.id")
        statement = _required_text(claim.get("statement"), "claim.statement")
        assumptions = _required_text(packet.get("assumption", {}).get("statement")
                                     if type(packet.get("assumption")) is dict else None,
                                     "assumption.statement")
        quantifier_scope = _required_text(
            context.get("quantifier_scope_to_review"), "quantifier_scope_to_review"
        )
        unresolved = _required_text(
            context.get("unresolved_global_bridge"), "unresolved_global_bridge"
        )
        if claim_id in seen:
            raise ValueError("duplicate candidate claim ID")
        seen.add(claim_id)
        provenance = claim.get("provenance")
        if type(provenance) is not list or not provenance or not isinstance(provenance[0], str):
            raise ValueError("claim provenance must preserve the REMETHEON route identity")
        try:
            provenance_record = json.loads(provenance[0])
        except (TypeError, ValueError):
            raise ValueError("claim provenance is not valid JSON") from None
        if type(provenance_record) is not dict:
            raise ValueError("claim provenance must decode to an object")
        route_id = _required_text(provenance_record.get("route_id"), "provenance.route_id")
        source_claim_ref = _required_text(provenance_record.get("claim_ref"), "provenance.claim_ref")
        task_id = _task_id(track, claim_id, route_id)
        tasks.append({
            "task_id": task_id,
            "track": track,
            "source_claim_id": claim_id,
            "source_traceable_claim_ref": source_claim_ref,
            "source_route_id": route_id,
            "candidate_statement": statement,
            "assumptions_verbatim": assumptions,
            "quantifier_scope_for_expert_review": quantifier_scope,
            "unresolved_global_bridge": unresolved,
            "formalization_steps": [
                "Have a domain expert normalize all quantifiers and definitions.",
                "Decompose the assumption record into explicit, independently justified hypotheses.",
                "Check that the candidate is not equivalent to or circularly dependent on the target conjecture.",
                "Identify prerequisites and formulate the smallest nontrivial sublemma.",
                "Write Lean/Mathlib declarations only after the mathematical specification is approved.",
                "Run the pinned IMIA Lean toolchain and record the exact kernel-check result.",
            ],
            "status": "DRAFT_REQUIRES_HUMAN_SPECIFICATION",
            "lean_source_generated": False,
            "kernel_check_status": "NOT_RUN",
            "proof_registry_write": False,
            "claim_promotion": False,
            "millennium_problem_solved": False,
        })

    return {
        "schema": PLAN_SCHEMA,
        "source_intake_schema": INTAKE_SCHEMA,
        "status": "PLANNING_ONLY",
        "tasks": tasks,
        "safeguards": {
            "human_specification_required": True,
            "lean_source_generated": False,
            "kernel_check_performed": False,
            "proof_registry_mutated": False,
            "claim_promoted": False,
            "millennium_problem_solved": False,
        },
        "limitations": [
            "A task plan is not a mathematical proof or formalization.",
            "Candidate statements and assumptions remain unverified.",
            "A Lean kernel check can validate only the encoded proposition and supplied dependencies.",
            "A checked sublemma does not by itself establish the full Millennium target.",
        ],
    }
