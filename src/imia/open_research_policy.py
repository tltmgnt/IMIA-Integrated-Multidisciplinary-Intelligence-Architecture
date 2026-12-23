"""Policy boundary separating open-ended research from knowledge acceptance.

Exploration is not blocked by missing or unverified evidence. Operational controls
apply independently to resource use and consequential external effects. Knowledge
promotion has a separate evidence-state gate.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any

SCHEMA = "imia.open-research-policy.v1"

EXPLORATORY_ACTIONS = frozenset({
    "EXPLORE", "GENERATE_HYPOTHESIS", "FORM_COMPETING_THEORIES",
    "DESIGN_EXPERIMENT", "RUN_INTERNAL_EXPERIMENT", "INVESTIGATE_CONTRADICTION",
    "CROSS_DOMAIN_SEARCH", "REVISE_HYPOTHESIS",
})
PROMOTION_ACTIONS = frozenset({"PROMOTE_KNOWLEDGE"})
KNOWN_ACTIONS = EXPLORATORY_ACTIONS | PROMOTION_ACTIONS | frozenset({
    "ACCESS_EXTERNAL_RESOURCE", "EXTERNAL_ACTION",
})
SUPPORTED_EVIDENCE_STATES = frozenset({
    "COMPUTATIONALLY_SUPPORTED", "FORMALLY_VERIFIED",
    "EXPERIMENTALLY_SUPPORTED", "INDEPENDENTLY_REPLICATED",
})


@dataclass(frozen=True)
class ResearchRequest:
    request_id: str
    action: str
    estimated_cost: float = 0.0
    evidence_state: str = "UNVERIFIED"
    requires_external_effect: bool = False
    sensitive: bool = False
    irreversible: bool = False
    physical_world: bool = False
    requires_approval: bool = False

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            errors.append("request_id must be non-empty")
        if not isinstance(self.action, str) or not self.action.strip():
            errors.append("action must be non-empty")
        if (isinstance(self.estimated_cost, bool)
                or not isinstance(self.estimated_cost, (int, float))
                or not math.isfinite(self.estimated_cost)
                or self.estimated_cost < 0):
            errors.append("estimated_cost must be a finite non-negative number")
        if not isinstance(self.evidence_state, str) or not self.evidence_state.strip():
            errors.append("evidence_state must be non-empty")
        for name in ("requires_external_effect", "sensitive", "irreversible",
                     "physical_world", "requires_approval"):
            if type(getattr(self, name)) is not bool:
                errors.append(f"{name} must be a boolean")
        return errors


@dataclass(frozen=True)
class OpenResearchPolicy:
    max_estimated_cost: float = 100.0
    require_approval_for_external_effects: bool = True
    require_approval_for_sensitive_actions: bool = True
    require_approval_for_irreversible_actions: bool = True
    require_approval_for_physical_world_actions: bool = True
    schema: str = SCHEMA

    def validate(self) -> list[str]:
        errors = []
        if self.schema != SCHEMA:
            errors.append("unsupported open-research policy schema")
        if (isinstance(self.max_estimated_cost, bool)
                or not isinstance(self.max_estimated_cost, (int, float))
                or not math.isfinite(self.max_estimated_cost)
                or self.max_estimated_cost < 0):
            errors.append("max_estimated_cost must be finite and non-negative")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_research_request(
    request: ResearchRequest,
    policy: OpenResearchPolicy = OpenResearchPolicy(),
    *,
    approval_granted: bool = False,
) -> dict[str, Any]:
    """Evaluate operational permission separately from epistemic acceptance.

    An exploratory request is not denied because its evidence is unknown,
    hypothesized, contradicted or incomplete. Promotion is not exploration and
    requires a supported evidence state. Approval never converts evidence into
    support; it only satisfies an operational approval gate.
    """
    errors = request.validate() + policy.validate()
    if errors:
        return {
            "schema": SCHEMA, "allowed": False, "decision": "INVALID_REQUEST",
            "errors": errors, "evidence_gate_applied": False,
            "scientific_truth_established": False,
        }

    if request.action not in KNOWN_ACTIONS:
        return {
            "schema": SCHEMA, "allowed": False, "decision": "UNKNOWN_ACTION",
            "errors": ["action is not registered in the research policy"],
            "evidence_gate_applied": False, "scientific_truth_established": False,
        }

    if request.estimated_cost > policy.max_estimated_cost:
        return {
            "schema": SCHEMA, "allowed": False, "decision": "RESOURCE_LIMIT",
            "errors": ["estimated cost exceeds policy budget"],
            "evidence_gate_applied": False, "scientific_truth_established": False,
        }

    if request.action in PROMOTION_ACTIONS:
        if request.evidence_state not in SUPPORTED_EVIDENCE_STATES:
            return {
                "schema": SCHEMA, "allowed": False, "decision": "EVIDENCE_GATE",
                "errors": ["knowledge promotion requires a supported evidence state"],
                "evidence_gate_applied": True,
                "exploration_blocked": False,
                "scientific_truth_established": False,
            }
        evidence_gate_applied = True
    else:
        evidence_gate_applied = False

    approval_required = (
        request.requires_approval
        or (request.requires_external_effect and policy.require_approval_for_external_effects)
        or (request.sensitive and policy.require_approval_for_sensitive_actions)
        or (request.irreversible and policy.require_approval_for_irreversible_actions)
        or (request.physical_world and policy.require_approval_for_physical_world_actions)
    )
    if approval_required and not approval_granted:
        return {
            "schema": SCHEMA, "allowed": False, "decision": "APPROVAL_REQUIRED",
            "errors": ["operational approval is required for this consequential action"],
            "evidence_gate_applied": evidence_gate_applied,
            "exploration_blocked": request.action in EXPLORATORY_ACTIONS,
            "scientific_truth_established": False,
        }

    return {
        "schema": SCHEMA, "allowed": True, "decision": "ALLOW",
        "errors": [], "evidence_gate_applied": evidence_gate_applied,
        "exploration_blocked": False,
        "epistemic_status": request.evidence_state,
        "approval_required": approval_required,
        "scientific_truth_established": False,
    }
