"""IMIA Milestone 219: experiment design and preregistration control.

Creates auditable experimental protocols from validated candidate hypotheses. This
module does not run experiments, issue ethics approvals, authenticate reviewers, or
register protocols with external registries. Those actions require external systems.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from imia.universal_hypothesis_generation_218 import CandidateHypothesis

PROTOCOL_STATES = frozenset({
    "DRAFT", "REVIEW_REQUIRED", "APPROVED_FOR_PREREGISTRATION",
    "PREREGISTERED", "READY_FOR_EXECUTION", "REJECTED", "INCONCLUSIVE",
})
ETHICS_STATES = frozenset({"NOT_ASSESSED", "NOT_REQUIRED", "PENDING", "APPROVED", "REJECTED"})
REVIEW_ROLES = frozenset({"DOMAIN_EXPERT", "METHODS_REVIEWER", "STATISTICIAN", "SAFETY_REVIEWER"})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text")
    return value.strip()


def _slug(value: str, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,99}", value):
        raise ValueError(f"{field} must be a lowercase identifier")
    return value


def _unique_text(values: Iterable[str], field: str) -> tuple[str, ...]:
    result = tuple(values)
    if not result or len(result) != len(set(result)):
        raise ValueError(f"{field} must contain unique, non-empty entries")
    for item in result:
        _text(item, field)
    return result


@dataclass(frozen=True)
class ExperimentalProtocol:
    protocol_id: str
    hypothesis_id: str
    hypothesis_sha256: str
    research_design: str
    independent_variables: tuple[str, ...]
    dependent_variables: tuple[str, ...]
    control_conditions: tuple[str, ...]
    measurement_methods: tuple[str, ...]
    units_and_operational_definitions: tuple[str, ...]
    sample_size_and_power_rationale: str
    statistical_analysis_plan: str
    randomization_and_blinding: str
    inclusion_and_exclusion_criteria: tuple[str, ...]
    missing_data_and_exclusion_policy: str
    stopping_rule: str
    predicted_observations: tuple[str, ...]
    rejection_conditions: tuple[str, ...]
    competing_explanations: tuple[str, ...]
    safety_and_ethics_considerations: str
    data_and_code_management_plan: str
    independent_replication_plan: str
    protocol_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "protocol_sha256"}

    def validate(self, hypothesis: CandidateHypothesis) -> "ExperimentalProtocol":
        hypothesis.validate()
        _slug(self.protocol_id, "protocol_id")
        if self.hypothesis_id != hypothesis.hypothesis_id or self.hypothesis_sha256 != hypothesis.hypothesis_sha256:
            raise ValueError("protocol must bind to the exact validated hypothesis digest")
        for field in ("research_design", "sample_size_and_power_rationale",
                      "statistical_analysis_plan", "randomization_and_blinding",
                      "missing_data_and_exclusion_policy", "stopping_rule",
                      "safety_and_ethics_considerations", "data_and_code_management_plan",
                      "independent_replication_plan"):
            _text(getattr(self, field), field)
        for field in ("independent_variables", "dependent_variables", "control_conditions",
                      "measurement_methods", "units_and_operational_definitions",
                      "inclusion_and_exclusion_criteria", "predicted_observations",
                      "rejection_conditions", "competing_explanations"):
            _unique_text(getattr(self, field), field)
        if not self.protocol_sha256 or self.protocol_sha256 != _digest(self.payload()):
            raise ValueError("protocol digest mismatch")
        return self


@dataclass(frozen=True)
class ReviewReceipt:
    reviewer_id: str
    organization_id: str
    role: str
    decision: str
    rationale_ref: str
    protocol_sha256: str

    def validate(self, protocol_sha256: str) -> "ReviewReceipt":
        for field in ("reviewer_id", "organization_id", "rationale_ref"):
            _slug(getattr(self, field), field)
        if self.role not in REVIEW_ROLES:
            raise ValueError("unsupported review role")
        if self.decision not in {"APPROVE", "REVISE", "REJECT"}:
            raise ValueError("unsupported review decision")
        if self.protocol_sha256 != protocol_sha256:
            raise ValueError("review receipt is not bound to this protocol digest")
        return self


@dataclass(frozen=True)
class PreregistrationRecord:
    protocol_id: str
    protocol_sha256: str
    registry_name: str
    registry_record_id: str
    registered_at_utc: str
    immutable_record_uri: str
    registration_receipt_ref: str
    preregistration_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "preregistration_sha256"}

    def validate(self, protocol: ExperimentalProtocol) -> "PreregistrationRecord":
        if self.protocol_id != protocol.protocol_id or self.protocol_sha256 != protocol.protocol_sha256:
            raise ValueError("preregistration must bind to the exact protocol")
        for field in ("registry_name", "registry_record_id", "registered_at_utc",
                      "immutable_record_uri", "registration_receipt_ref"):
            _text(getattr(self, field), field)
        if not self.preregistration_sha256 or self.preregistration_sha256 != _digest(self.payload()):
            raise ValueError("preregistration record digest mismatch")
        return self


def create_protocol(
    hypothesis: CandidateHypothesis, *, protocol_id: str, research_design: str,
    independent_variables: Iterable[str], dependent_variables: Iterable[str],
    control_conditions: Iterable[str], measurement_methods: Iterable[str],
    units_and_operational_definitions: Iterable[str],
    sample_size_and_power_rationale: str, statistical_analysis_plan: str,
    randomization_and_blinding: str, inclusion_and_exclusion_criteria: Iterable[str],
    missing_data_and_exclusion_policy: str, stopping_rule: str,
    safety_and_ethics_considerations: str, data_and_code_management_plan: str,
    independent_replication_plan: str,
) -> ExperimentalProtocol:
    """Create a protocol draft; all design content is explicitly supplied by a researcher."""
    hypothesis.validate()
    fields = dict(
        protocol_id=protocol_id, hypothesis_id=hypothesis.hypothesis_id,
        hypothesis_sha256=hypothesis.hypothesis_sha256,
        research_design=research_design,
        independent_variables=tuple(independent_variables),
        dependent_variables=tuple(dependent_variables),
        control_conditions=tuple(control_conditions),
        measurement_methods=tuple(measurement_methods),
        units_and_operational_definitions=tuple(units_and_operational_definitions),
        sample_size_and_power_rationale=sample_size_and_power_rationale,
        statistical_analysis_plan=statistical_analysis_plan,
        randomization_and_blinding=randomization_and_blinding,
        inclusion_and_exclusion_criteria=tuple(inclusion_and_exclusion_criteria),
        missing_data_and_exclusion_policy=missing_data_and_exclusion_policy,
        stopping_rule=stopping_rule,
        predicted_observations=hypothesis.predicted_observations,
        rejection_conditions=hypothesis.rejection_conditions,
        competing_explanations=hypothesis.competing_explanations,
        safety_and_ethics_considerations=safety_and_ethics_considerations,
        data_and_code_management_plan=data_and_code_management_plan,
        independent_replication_plan=independent_replication_plan,
    )
    protocol = ExperimentalProtocol(**fields, protocol_sha256=_digest(fields))
    return protocol.validate(hypothesis)


def assess_protocol(
    protocol: ExperimentalProtocol, hypothesis: CandidateHypothesis,
    reviews: Iterable[ReviewReceipt] = (), *, ethics_state: str = "NOT_ASSESSED",
    ethics_approval_ref: str | None = None,
) -> dict:
    """Evaluate gates; reviewer identities and ethics references are not authenticated here."""
    protocol.validate(hypothesis)
    if ethics_state not in ETHICS_STATES:
        raise ValueError("unsupported ethics state")
    receipts = tuple(r.validate(protocol.protocol_sha256) for r in reviews)
    if len({(r.reviewer_id, r.organization_id, r.role) for r in receipts}) != len(receipts):
        raise ValueError("duplicate reviewer receipt")
    decisions = [r.decision for r in receipts]
    required_roles = {"DOMAIN_EXPERT", "METHODS_REVIEWER", "STATISTICIAN"}
    approved_roles = {r.role for r in receipts if r.decision == "APPROVE"}
    approved = (
        required_roles <= approved_roles
        and all(x == "APPROVE" for x in decisions)
        and len({r.organization_id for r in receipts if r.decision == "APPROVE"}) >= 2
    )
    if ethics_state == "APPROVED":
        _text(ethics_approval_ref or "", "ethics_approval_ref")
    elif ethics_approval_ref:
        raise ValueError("ethics approval reference supplied without APPROVED status")
    elif ethics_state in {"PENDING", "REJECTED", "NOT_ASSESSED"}:
        approved = False
    if ethics_state == "REJECTED":
        state = "REJECTED"
    elif not approved:
        state = "REVIEW_REQUIRED"
    elif ethics_state in {"NOT_REQUIRED", "APPROVED"}:
        state = "APPROVED_FOR_PREREGISTRATION"
    else:
        state = "REVIEW_REQUIRED"
    return {
        "protocol_id": protocol.protocol_id,
        "protocol_sha256": protocol.protocol_sha256,
        "state": state,
        "required_review_roles": sorted(required_roles),
        "approved_review_roles": sorted(approved_roles),
        "review_count": len(receipts),
        "independent_organizations": len({r.organization_id for r in receipts if r.decision == "APPROVE"}),
        "ethics_state": ethics_state,
        "ethics_approval_ref": ethics_approval_ref,
        "reviewer_authentication": "NOT_PERFORMED",
        "ethics_approval_authentication": "NOT_PERFORMED",
        "preregistration_verified": False,
        "execution_authorized": False,
        "experiment_executed": False,
        "proof_validity": "NOT_VERIFIED",
    }


def record_preregistration(
    protocol: ExperimentalProtocol, hypothesis: CandidateHypothesis, assessment: dict,
    *, registry_name: str, registry_record_id: str, registered_at_utc: str,
    immutable_record_uri: str, registration_receipt_ref: str,
) -> PreregistrationRecord:
    """Record externally supplied registration metadata; does not contact a registry."""
    protocol.validate(hypothesis)
    if assessment.get("state") != "APPROVED_FOR_PREREGISTRATION":
        raise ValueError("protocol must pass review and ethics gates before registration")
    if assessment.get("protocol_sha256") != protocol.protocol_sha256:
        raise ValueError("assessment is not bound to this protocol")
    fields = dict(
        protocol_id=protocol.protocol_id, protocol_sha256=protocol.protocol_sha256,
        registry_name=_text(registry_name, "registry_name"),
        registry_record_id=_text(registry_record_id, "registry_record_id"),
        registered_at_utc=_text(registered_at_utc, "registered_at_utc"),
        immutable_record_uri=_text(immutable_record_uri, "immutable_record_uri"),
        registration_receipt_ref=_text(registration_receipt_ref, "registration_receipt_ref"),
    )
    record = PreregistrationRecord(**fields, preregistration_sha256=_digest(fields))
    return record.validate(protocol)


def evaluate_execution_gate(
    protocol: ExperimentalProtocol, hypothesis: CandidateHypothesis,
    assessment: dict, preregistration: PreregistrationRecord,
) -> dict:
    """Authorize readiness only from matching protocol, approvals, and registration metadata."""
    protocol.validate(hypothesis)
    preregistration.validate(protocol)
    ready = (
        assessment.get("state") == "APPROVED_FOR_PREREGISTRATION"
        and assessment.get("protocol_sha256") == protocol.protocol_sha256
        and assessment.get("ethics_state") in {"NOT_REQUIRED", "APPROVED"}
        and assessment.get("reviewer_authentication") == "NOT_PERFORMED"
        and preregistration.protocol_sha256 == protocol.protocol_sha256
    )
    return {
        "protocol_id": protocol.protocol_id,
        "protocol_sha256": protocol.protocol_sha256,
        "state": "READY_FOR_EXECUTION" if ready else "REVIEW_REQUIRED",
        "execution_authorized": ready,
        "execution_performed": False,
        "registration_metadata_recorded": True,
        "external_registry_authenticity": "NOT_VERIFIED",
        "reviewer_authentication": "NOT_PERFORMED",
        "ethics_approval_authentication": "NOT_PERFORMED",
        "scientific_findings_claimed": False,
        "proof_validity": "NOT_VERIFIED",
    }


def validate_execution_gate(report: dict) -> bool:
    if report.get("execution_performed") is not False:
        raise ValueError("execution gate report cannot claim experiment execution")
    if report.get("scientific_findings_claimed") is not False:
        raise ValueError("execution gate cannot claim scientific findings")
    if report.get("proof_validity") != "NOT_VERIFIED":
        raise ValueError("proof validity must remain NOT_VERIFIED")
    if report.get("execution_authorized") != (report.get("state") == "READY_FOR_EXECUTION"):
        raise ValueError("execution authorization and state disagree")
    if report.get("external_registry_authenticity") != "NOT_VERIFIED":
        raise ValueError("external registry authenticity cannot be asserted")
    return True
