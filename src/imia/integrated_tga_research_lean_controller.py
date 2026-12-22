"""Integrated TGA/research/evidence feedback controller.

This controller plans from declared gaps and reconciles supplied execution
receipts into the append-only evidence ledger. It does not launch agents or
Lean, authenticate callbacks, or close a mathematical obligation merely because
a caller labels a receipt VERIFIED.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable, Optional

from .topological_gap_solution_engine import (
    GapObligation, MathematicalState, ResearchAction, TopologicalGapReport,
    evaluate_topological_gaps,
)
from .verification_evidence_ledger import (
    VerificationEvidenceLedger, VerificationEvidenceRecord,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")
_RECEIPT_OUTCOMES = frozenset({
    "OBSERVED", "SUPPORTED", "CONTRADICTED", "INCONCLUSIVE", "VERIFIED", "REJECTED"
})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name, optional=False):
    if optional and value is None:
        return
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class ResearchExecutionReceipt:
    receipt_id: str
    action_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    gap_id: str
    obligation_id: str
    candidate_id: str
    source_sha256: str
    artifact_sha256: str
    execution_status: str
    evidence_kind: str
    verification_method: str
    verifier_id: str
    provenance_ref: str
    recorded_at_utc: str
    verifier_report_sha256: Optional[str] = None
    environment_sha256: Optional[str] = None
    policy_sha256: Optional[str] = None

    def validate(self):
        for name in ("receipt_id", "action_id", "problem_id", "statement_id",
                     "gap_id", "obligation_id", "candidate_id", "execution_status",
                     "evidence_kind", "verification_method", "verifier_id",
                     "provenance_ref", "recorded_at_utc"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "artifact_sha256"):
            _sha(getattr(self, name), name)
        for name in ("verifier_report_sha256", "environment_sha256", "policy_sha256"):
            _sha(getattr(self, name), name, optional=True)
        if self.execution_status not in _RECEIPT_OUTCOMES:
            raise ValueError("unsupported execution_status")
        return self


@dataclass(frozen=True)
class ReceiptAssessment:
    receipt_id: str
    action_id: str
    obligation_id: str
    evidence_id: str
    accepted_into_ledger: bool
    disposition: str
    blockers: tuple[str, ...]
    record_sha256: str


@dataclass(frozen=True)
class ResearchFeedbackCycle:
    cycle_id: str
    gap_report_sha256: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    ranked_action_ids: tuple[str, ...]
    receipt_assessments: tuple[ReceiptAssessment, ...]
    ledger_before_sha256: str
    ledger_after_sha256: str
    evidence_record_count: int
    verified_receipt_count: int
    pending_external_validation_count: int
    rejected_receipt_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def ledger_tip(ledger: VerificationEvidenceLedger) -> str:
    ledger.validate()
    return ledger.records[-1].record_sha256 if ledger.records else "0" * 64


def run_research_feedback_cycle(
    cycle_id: str,
    current: MathematicalState,
    target: MathematicalState,
    obligations: Iterable[GapObligation],
    actions: Iterable[ResearchAction],
    receipts: Iterable[ResearchExecutionReceipt],
    ledger: VerificationEvidenceLedger,
) -> tuple[TopologicalGapReport, ResearchFeedbackCycle, VerificationEvidenceLedger]:
    """Assess gaps, reconcile exact-bound receipts, and append accepted evidence.

    A VERIFIED receipt is recorded as a caller-declared verification assertion.
    Its status is deliberately not promoted to theorem proof or gap closure.
    """
    _required(cycle_id, "cycle_id")
    current.validate()
    target.validate()
    ledger.validate()
    obligation_rows = tuple(obligations)
    action_rows = tuple(actions)
    receipt_rows = tuple(receipts)
    gap_report = evaluate_topological_gaps(
        cycle_id, current, target, obligation_rows, action_rows
    )
    actions_by_id = {x.action_id: x for x in action_rows}
    obligations_by_id = {x.obligation_id: x for x in obligation_rows}
    gaps_by_id = {x.gap_id: x for x in gap_report.gaps}
    if len(actions_by_id) != len(action_rows):
        raise ValueError("duplicate research action ID")
    if len({x.receipt_id for x in receipt_rows}) != len(receipt_rows):
        raise ValueError("duplicate receipt ID")
    before = ledger_tip(ledger)
    updated = ledger
    assessments = []
    evidence_ids = {x.evidence_id for x in ledger.records}
    for receipt in receipt_rows:
        receipt.validate()
        blockers = []
        action = actions_by_id.get(receipt.action_id)
        obligation = obligations_by_id.get(receipt.obligation_id)
        if action is None:
            blockers.append("UNKNOWN_RESEARCH_ACTION")
        elif action.gap_id != receipt.gap_id:
            blockers.append("ACTION_GAP_BINDING_MISMATCH")
        if obligation is None:
            blockers.append("UNKNOWN_GAP_OBLIGATION")
        elif (obligation.gap_id, obligation.problem_id, obligation.statement_id,
              obligation.statement_version, obligation.statement_sha256) != (
              receipt.gap_id, receipt.problem_id, receipt.statement_id,
              receipt.statement_version, receipt.statement_sha256):
            blockers.append("OBLIGATION_BINDING_MISMATCH")
        if (receipt.problem_id, receipt.statement_id, receipt.statement_version,
            receipt.statement_sha256) != (
            current.problem_id, current.statement_id, current.statement_version,
            current.statement_sha256):
            blockers.append("THEOREM_BINDING_MISMATCH")
        if receipt.gap_id not in gaps_by_id:
            blockers.append("GAP_NOT_PRESENT_IN_CURRENT_REPORT")
        evidence_id = "cycle:" + cycle_id + ":receipt:" + receipt.receipt_id
        if evidence_id in evidence_ids:
            blockers.append("DUPLICATE_EVIDENCE_ID")
        if blockers:
            assessments.append(ReceiptAssessment(
                receipt.receipt_id, receipt.action_id, receipt.obligation_id,
                evidence_id, False, "REJECTED_BINDING", tuple(sorted(set(blockers))), ""
            ))
            continue
        try:
            updated, record = updated.append(
                evidence_id=evidence_id,
                recorded_at_utc=receipt.recorded_at_utc,
                problem_id=receipt.problem_id, statement_id=receipt.statement_id,
                statement_version=receipt.statement_version,
                statement_sha256=receipt.statement_sha256,
                gap_id=receipt.gap_id, obligation_id=receipt.obligation_id,
                candidate_id=receipt.candidate_id,
                source_sha256=receipt.source_sha256,
                artifact_sha256=receipt.artifact_sha256,
                evidence_kind=receipt.evidence_kind,
                outcome=receipt.execution_status,
                verification_method=receipt.verification_method,
                verifier_id=receipt.verifier_id,
                verifier_report_sha256=receipt.verifier_report_sha256,
                provenance_ref=receipt.provenance_ref,
                environment_sha256=receipt.environment_sha256,
                policy_sha256=receipt.policy_sha256,
            )
        except ValueError as exc:
            assessments.append(ReceiptAssessment(
                receipt.receipt_id, receipt.action_id, receipt.obligation_id,
                evidence_id, False, "REJECTED_LEDGER_VALIDATION", (str(exc),), ""
            ))
            continue
        evidence_ids.add(evidence_id)
        disposition = (
            "VERIFIED_ASSERTION_RECORDED_REQUIRES_EXTERNAL_VALIDATION"
            if receipt.execution_status == "VERIFIED" else
            "EVIDENCE_RECORDED_REQUIRES_REVIEW"
        )
        assessments.append(ReceiptAssessment(
            receipt.receipt_id, receipt.action_id, receipt.obligation_id,
            evidence_id, True, disposition, (), record.record_sha256
        ))
    verified = sum(x.accepted_into_ledger and
                   x.disposition == "VERIFIED_ASSERTION_RECORDED_REQUIRES_EXTERNAL_VALIDATION"
                   for x in assessments)
    rejected = sum(not x.accepted_into_ledger for x in assessments)
    pending = sum(x.accepted_into_ledger and x.disposition !=
                  "VERIFIED_ASSERTION_RECORDED_REQUIRES_EXTERNAL_VALIDATION"
                  for x in assessments)
    if rejected:
        decision = "CYCLE_REQUIRES_RECEIPT_REPAIR"
    elif verified or pending:
        decision = "EVIDENCE_RECORDED_GAP_REASSESSMENT_REQUIRES_EXTERNAL_VALIDATION"
    elif gap_report.gaps:
        decision = "GAPS_IDENTIFIED_RESEARCH_ACTIONS_REQUIRED"
    else:
        decision = "NO_DECLARED_STRUCTURAL_GAPS_REQUIRES_FORMAL_VERIFICATION"
    payload = {
        "cycle_id": cycle_id, "gap_report_sha256": gap_report.report_sha256,
        "problem_id": current.problem_id, "statement_id": current.statement_id,
        "statement_version": current.statement_version,
        "statement_sha256": current.statement_sha256,
        "ranked_action_ids": tuple(x.action_id for x in gap_report.ranked_actions),
        "receipt_assessments": [asdict(x) for x in assessments],
        "ledger_before_sha256": before, "ledger_after_sha256": ledger_tip(updated),
        "evidence_record_count": len(updated.records) - len(ledger.records),
        "verified_receipt_count": verified,
        "pending_external_validation_count": pending,
        "rejected_receipt_count": rejected, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    cycle = ResearchFeedbackCycle(
        cycle_id, gap_report.report_sha256, current.problem_id,
        current.statement_id, current.statement_version, current.statement_sha256,
        tuple(x.action_id for x in gap_report.ranked_actions), tuple(assessments),
        before, ledger_tip(updated), len(updated.records) - len(ledger.records),
        verified, pending, rejected, decision, _digest(payload)
    )
    validate_feedback_cycle(cycle, gap_report, ledger, updated)
    return gap_report, cycle, updated


def validate_feedback_cycle(cycle: ResearchFeedbackCycle,
                            gap_report: TopologicalGapReport,
                            ledger_before: VerificationEvidenceLedger,
                            ledger_after: VerificationEvidenceLedger) -> None:
    if not isinstance(cycle, ResearchFeedbackCycle):
        raise ValueError("ResearchFeedbackCycle required")
    ledger_before.validate()
    ledger_after.validate()
    if cycle.gap_report_sha256 != gap_report.report_sha256:
        raise ValueError("gap report binding mismatch")
    if cycle.ledger_before_sha256 != ledger_tip(ledger_before):
        raise ValueError("ledger-before binding mismatch")
    if cycle.ledger_after_sha256 != ledger_tip(ledger_after):
        raise ValueError("ledger-after binding mismatch")
    if cycle.evidence_record_count != len(ledger_after.records) - len(ledger_before.records):
        raise ValueError("evidence record count mismatch")
    if cycle.proof_validity != "NOT_VERIFIED" or cycle.theorem_resolution != "NOT_ASSESSED" or cycle.claim_state_mutated:
        raise ValueError("proof-state safeguards violated")
    payload = {
        "cycle_id": cycle.cycle_id, "gap_report_sha256": cycle.gap_report_sha256,
        "problem_id": cycle.problem_id, "statement_id": cycle.statement_id,
        "statement_version": cycle.statement_version,
        "statement_sha256": cycle.statement_sha256,
        "ranked_action_ids": cycle.ranked_action_ids,
        "receipt_assessments": [asdict(x) for x in cycle.receipt_assessments],
        "ledger_before_sha256": cycle.ledger_before_sha256,
        "ledger_after_sha256": cycle.ledger_after_sha256,
        "evidence_record_count": cycle.evidence_record_count,
        "verified_receipt_count": cycle.verified_receipt_count,
        "pending_external_validation_count": cycle.pending_external_validation_count,
        "rejected_receipt_count": cycle.rejected_receipt_count,
        "decision": cycle.decision, "proof_validity": cycle.proof_validity,
        "theorem_resolution": cycle.theorem_resolution,
        "claim_state_mutated": cycle.claim_state_mutated,
    }
    if _digest(payload) != cycle.report_sha256:
        raise ValueError("feedback cycle digest mismatch")
    return None
