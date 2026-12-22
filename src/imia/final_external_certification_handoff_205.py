"""Final external mathematical certification handoff (IMIA Milestone 205).

Consolidates package-bound gate receipts and a signed external certification
decision. It never infers proof validity from workflow readiness or a reviewer
vote. Trust roots, reviewer qualification, Lean execution, and mathematical
judgment remain external dependencies.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Callable, Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_GATES = (
    "STATEMENT_IDENTITY", "THEOREM_EQUIVALENCE", "ARTIFACT_INTEGRITY",
    "LEAN_KERNEL_EXECUTION", "INDEPENDENT_REPRODUCTION",
    "REVIEWER_AUTHENTICATION", "MATHEMATICAL_REVIEW",
    "ADVERSARIAL_REVIEW", "INDEPENDENT_AUDIT",
)
_GATE_STATES = frozenset({"PASS", "FAIL", "INCONCLUSIVE", "MISSING"})
_EXTERNAL_DECISIONS = frozenset({"ACCEPT", "REJECT", "INCONCLUSIVE"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class CertificationGateReceipt:
    gate_id: str
    state: str
    package_sha256: str
    evidence_sha256: str
    source_report_sha256: str
    assessor_id: str
    organization_id: str

    def validate(self, expected_package_sha256):
        if self.gate_id not in _REQUIRED_GATES:
            raise ValueError("unknown certification gate")
        if self.state not in _GATE_STATES:
            raise ValueError("unsupported gate state")
        for name in ("assessor_id", "organization_id"):
            _required(getattr(self, name), name)
        for name in ("package_sha256", "evidence_sha256", "source_report_sha256"):
            _sha(getattr(self, name), name)
        if self.package_sha256 != expected_package_sha256:
            raise ValueError("gate receipt package digest mismatch")


@dataclass(frozen=True)
class ExternalCertificationDecision:
    decision_id: str
    problem_id: str
    package_sha256: str
    handoff_report_sha256: str
    decision: str
    rationale_sha256: str
    authority_id: str
    organization_id: str
    key_id: str
    nonce: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate(self, problem_id, package_sha256, handoff_report_sha256):
        for name in ("decision_id", "authority_id", "organization_id",
                     "key_id", "nonce", "signature"):
            _required(getattr(self, name), name)
        if self.problem_id != problem_id or self.package_sha256 != package_sha256:
            raise ValueError("external decision package/problem binding mismatch")
        if self.handoff_report_sha256 != handoff_report_sha256:
            raise ValueError("external decision does not bind this handoff report")
        if self.decision not in _EXTERNAL_DECISIONS:
            raise ValueError("unsupported external certification decision")
        _sha(self.package_sha256, "package_sha256")
        _sha(self.handoff_report_sha256, "handoff_report_sha256")
        _sha(self.rationale_sha256, "rationale_sha256")


@dataclass(frozen=True)
class CertificationHandoffReport:
    problem_id: str
    package_sha256: str
    gate_receipts: tuple[CertificationGateReceipt, ...]
    passed_gate_ids: tuple[str, ...]
    failed_gate_ids: tuple[str, ...]
    inconclusive_gate_ids: tuple[str, ...]
    missing_gate_ids: tuple[str, ...]
    status: str
    decision: str
    report_sha256: str
    external_decision_id: str = ""
    external_authority_verified: bool = False
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def build_certification_handoff(
    problem_id: str,
    package_sha256: str,
    gate_receipts: Iterable[CertificationGateReceipt],
) -> CertificationHandoffReport:
    """Build a fail-closed handoff report for one exact candidate package."""
    if problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("unknown or non-open Millennium problem")
    _sha(package_sha256, "package_sha256")
    rows = tuple(gate_receipts)
    by_gate = {}
    for item in rows:
        if not isinstance(item, CertificationGateReceipt):
            raise ValueError("CertificationGateReceipt records required")
        item.validate(package_sha256)
        if item.gate_id in by_gate:
            raise ValueError("duplicate certification gate receipt")
        by_gate[item.gate_id] = item
    if set(by_gate) - set(_REQUIRED_GATES):
        raise ValueError("unknown gate receipt")
    ordered = tuple(by_gate[x] for x in _REQUIRED_GATES if x in by_gate)
    passed = tuple(x for x in _REQUIRED_GATES if x in by_gate and by_gate[x].state == "PASS")
    failed = tuple(x for x in _REQUIRED_GATES if x in by_gate and by_gate[x].state == "FAIL")
    inconclusive = tuple(x for x in _REQUIRED_GATES if x in by_gate and by_gate[x].state == "INCONCLUSIVE")
    missing = tuple(x for x in _REQUIRED_GATES if x not in by_gate or by_gate[x].state == "MISSING")
    if failed:
        status, decision = "REJECTED", "CERTIFICATION_HANDOFF_REJECTED_BY_FAILED_GATE"
    elif inconclusive:
        status, decision = "INCONCLUSIVE", "CERTIFICATION_HANDOFF_INCONCLUSIVE"
    elif missing or len(passed) != len(_REQUIRED_GATES):
        status, decision = "BLOCKED", "CERTIFICATION_HANDOFF_BLOCKED_BY_MISSING_GATE_EVIDENCE"
    else:
        status, decision = "READY_FOR_EXTERNAL_CERTIFICATION", "READY_FOR_EXTERNAL_CERTIFICATION"
    payload = {
        "problem_id": problem_id, "package_sha256": package_sha256,
        "gate_receipts": [asdict(x) for x in ordered],
        "passed_gate_ids": passed, "failed_gate_ids": failed,
        "inconclusive_gate_ids": inconclusive, "missing_gate_ids": missing,
        "status": status, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return CertificationHandoffReport(
        problem_id, package_sha256, ordered, passed, failed, inconclusive,
        missing, status, decision, _digest(payload))


def apply_external_certification_decision(
    report: CertificationHandoffReport,
    external_decision: ExternalCertificationDecision,
    *,
    trusted_signature_verifier: Callable[[str, bytes, str], bool] | None = None,
) -> CertificationHandoffReport:
    """Attach an authenticated authority decision to an eligible handoff."""
    validate_certification_handoff_report(report)
    if report.status != "READY_FOR_EXTERNAL_CERTIFICATION":
        raise ValueError("external decision cannot be applied to a non-ready handoff")
    if not isinstance(external_decision, ExternalCertificationDecision):
        raise ValueError("ExternalCertificationDecision required")
    external_decision.validate(report.problem_id, report.package_sha256, report.report_sha256)
    if trusted_signature_verifier is None:
        raise ValueError("trusted external authority verifier is required")
    try:
        verified = bool(trusted_signature_verifier(
            external_decision.key_id, _canonical(external_decision.unsigned_payload()),
            external_decision.signature))
    except Exception:
        verified = False
    if not verified:
        raise ValueError("external certification authority signature not verified")
    if external_decision.decision == "REJECT":
        status, decision = "REJECTED", "EXTERNAL_AUTHORITY_REJECTED_CERTIFICATION"
    elif external_decision.decision == "INCONCLUSIVE":
        status, decision = "INCONCLUSIVE", "EXTERNAL_AUTHORITY_DECISION_INCONCLUSIVE"
    else:
        status, decision = "EXTERNAL_DECISION_ACCEPTED_REQUIRES_PROOF_STATE_AUTHORITY", "EXTERNAL_AUTHORITY_ACCEPTED_HANDOFF"
    payload = {
        "problem_id": report.problem_id, "package_sha256": report.package_sha256,
        "gate_receipts": [asdict(x) for x in report.gate_receipts],
        "passed_gate_ids": report.passed_gate_ids, "failed_gate_ids": report.failed_gate_ids,
        "inconclusive_gate_ids": report.inconclusive_gate_ids, "missing_gate_ids": report.missing_gate_ids,
        "status": status, "decision": decision,
        "external_decision_id": external_decision.decision_id,
        "external_authority_verified": True,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return CertificationHandoffReport(
        report.problem_id, report.package_sha256, report.gate_receipts,
        report.passed_gate_ids, report.failed_gate_ids, report.inconclusive_gate_ids,
        report.missing_gate_ids, status, decision, _digest(payload),
        external_decision.decision_id, True)


def validate_certification_handoff_report(report: CertificationHandoffReport) -> bool:
    if not isinstance(report, CertificationHandoffReport):
        raise ValueError("CertificationHandoffReport required")
    if report.problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("unknown problem")
    _sha(report.package_sha256, "package_sha256")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("handoff cannot promote proof state")
    ids = tuple(x.gate_id for x in report.gate_receipts)
    if len(ids) != len(set(ids)) or any(x not in _REQUIRED_GATES for x in ids):
        raise ValueError("invalid gate receipt coverage")
    for item in report.gate_receipts:
        item.validate(report.package_sha256)
    if report.external_authority_verified:
        if not report.external_decision_id:
            raise ValueError("verified external authority decision ID missing")
        expected_statuses = {
            "EXTERNAL_AUTHORITY_ACCEPTED_HANDOFF": "EXTERNAL_DECISION_ACCEPTED_REQUIRES_PROOF_STATE_AUTHORITY",
            "EXTERNAL_AUTHORITY_REJECTED_CERTIFICATION": "REJECTED",
            "EXTERNAL_AUTHORITY_DECISION_INCONCLUSIVE": "INCONCLUSIVE",
        }
        if expected_statuses.get(report.decision) != report.status:
            raise ValueError("external decision status mismatch")
    else:
        expected = build_certification_handoff(report.problem_id, report.package_sha256, report.gate_receipts)
        if (report.passed_gate_ids, report.failed_gate_ids, report.inconclusive_gate_ids,
            report.missing_gate_ids, report.status, report.decision) != (
            expected.passed_gate_ids, expected.failed_gate_ids, expected.inconclusive_gate_ids,
            expected.missing_gate_ids, expected.status, expected.decision):
            raise ValueError("handoff summary conflicts with gate receipts")
    payload = {
        "problem_id": report.problem_id, "package_sha256": report.package_sha256,
        "gate_receipts": [asdict(x) for x in report.gate_receipts],
        "passed_gate_ids": report.passed_gate_ids, "failed_gate_ids": report.failed_gate_ids,
        "inconclusive_gate_ids": report.inconclusive_gate_ids, "missing_gate_ids": report.missing_gate_ids,
        "status": report.status, "decision": report.decision,
        "proof_validity": report.proof_validity, "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": False,
    }
    if report.external_authority_verified:
        payload["external_decision_id"] = report.external_decision_id
        payload["external_authority_verified"] = True
    if _digest(payload) != report.report_sha256:
        raise ValueError("handoff report digest mismatch")
    return True


def build_six_problem_certification_portfolio(
    reports_by_problem: dict[str, CertificationHandoffReport],
):
    """Aggregate six handoff reports in canonical order; missing dossiers block."""
    if not isinstance(reports_by_problem, dict) or set(reports_by_problem) - set(OPEN_PROBLEM_IDS):
        raise ValueError("reports_by_problem must be a canonical problem mapping")
    rows = []
    for problem_id in OPEN_PROBLEM_IDS:
        report = reports_by_problem.get(problem_id)
        if report is None:
            rows.append((problem_id, "BLOCKED", "DOSSIER_NOT_PROVIDED", ""))
            continue
        validate_certification_handoff_report(report)
        if report.problem_id != problem_id:
            raise ValueError("portfolio report key/problem mismatch")
        rows.append((problem_id, report.status, report.decision, report.report_sha256))
    blocked = sum(x[1] == "BLOCKED" for x in rows)
    ready = sum(x[1] == "READY_FOR_EXTERNAL_CERTIFICATION" for x in rows)
    rejected = sum(x[1] == "REJECTED" for x in rows)
    inconclusive = sum(x[1] == "INCONCLUSIVE" for x in rows)
    payload = {
        "problem_reports": rows, "expected_problem_ids": OPEN_PROBLEM_IDS,
        "blocked_count": blocked, "ready_count": ready,
        "rejected_count": rejected, "inconclusive_count": inconclusive,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return {
        "problem_reports": tuple(rows), "blocked_count": blocked,
        "ready_count": ready, "rejected_count": rejected,
        "inconclusive_count": inconclusive,
        "report_sha256": _digest(payload), "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
