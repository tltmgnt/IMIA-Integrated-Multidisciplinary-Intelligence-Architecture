"""Dual-pathway BLOCK / UNBLOCK controller for IMIA (Milestone 201)."""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Callable, Iterable, Mapping

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
GATE_POLICY = (
    ("B1_STATEMENT", "STATEMENT_V1", "Register the exact intended statement, version, and digest."),
    ("B2_FORMALIZATION", "FORMALIZATION_V1", "Obtain qualified human review of theorem-to-problem semantic equivalence."),
    ("B3_ARTIFACTS", "ARTIFACT_INTEGRITY_V1", "Verify exact source, proof, project, dependency, and toolchain artifacts."),
    ("B4_KERNEL", "KERNEL_EXECUTION_V1", "Obtain authenticated execution evidence from the intended Lean kernel/toolchain."),
    ("B5_REPRODUCTION", "INDEPENDENT_REPRODUCTION_V1", "Reproduce the same bound package in independent environments."),
    ("B6_REVIEW", "EXTERNAL_REVIEW_V1", "Authenticate independent qualified external reviewers and signed decisions."),
    ("B7_MATHEMATICS", "MATHEMATICAL_CORRECTNESS_V1", "Obtain a documented mathematical correctness assessment."),
    ("B8_CERTIFICATION", "EXTERNAL_CERTIFICATION_V1", "Record the final external certification decision."),
)
_GATE_BY_ID = {row[0]: row for row in GATE_POLICY}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class Blocker:
    gate_id: str
    acceptance_criteria_id: str
    remediation_action: str


@dataclass(frozen=True)
class BlockAssessment:
    problem_id: str
    decision: str
    satisfied_gate_ids: tuple[str, ...]
    blockers: tuple[Blocker, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class RemediationEvidence:
    evidence_id: str
    problem_id: str
    gate_id: str
    acceptance_criteria_id: str
    artifact_sha256: str
    issuer_id: str
    organization_id: str
    nonce: str
    issued_at_utc: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate(self):
        for name in ("evidence_id", "problem_id", "gate_id",
                     "acceptance_criteria_id", "issuer_id", "organization_id",
                     "nonce", "issued_at_utc", "signature"):
            _required(getattr(self, name), name)
        _sha(self.artifact_sha256, "artifact_sha256")
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("evidence references a non-open Millennium problem")
        if self.gate_id not in _GATE_BY_ID:
            raise ValueError("unknown gate_id")
        if self.acceptance_criteria_id != _GATE_BY_ID[self.gate_id][1]:
            raise ValueError("acceptance criteria does not match gate policy")


@dataclass(frozen=True)
class GateRemediation:
    gate_id: str
    acceptance_criteria_id: str
    verified_evidence_ids: tuple[str, ...]
    verified_organization_count: int
    status: str
    blockers: tuple[str, ...]


@dataclass(frozen=True)
class UnblockAssessment:
    problem_id: str
    decision: str
    resolved_gate_ids: tuple[str, ...]
    remaining_blockers: tuple[Blocker, ...]
    remediations: tuple[GateRemediation, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


@dataclass(frozen=True)
class SixProblemControlReport:
    problem_assessments: tuple[BlockAssessment, ...]
    expected_problem_ids: tuple[str, ...]
    covered_problem_ids: tuple[str, ...]
    blocked_problem_count: int
    eligible_for_external_review_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def evaluate_block_gate(problem_id: str, gate_results: Mapping[str, bool | None]) -> BlockAssessment:
    """Fail closed: missing, None, and False gate inputs remain blockers."""
    if problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("only the six canonical open Millennium problems are eligible")
    if not isinstance(gate_results, Mapping):
        raise ValueError("gate_results must be a mapping")
    unknown = set(gate_results) - set(_GATE_BY_ID)
    if unknown:
        raise ValueError("unknown gate IDs: " + ",".join(sorted(unknown)))
    blockers, satisfied = [], []
    for gate_id, criteria_id, action in GATE_POLICY:
        value = gate_results.get(gate_id)
        if value is True:
            satisfied.append(gate_id)
        else:
            if value is not False and value is not None:
                raise ValueError("gate values must be True, False, or None")
            blockers.append(Blocker(gate_id, criteria_id, action))
    return BlockAssessment(problem_id,
        "BLOCKED" if blockers else "ELIGIBLE_FOR_FINAL_EXTERNAL_REVIEW",
        tuple(satisfied), tuple(blockers))


def assess_unblock(assessment: BlockAssessment, evidence: Iterable[RemediationEvidence], *,
                   trusted_signature_verifier: Callable[[str, bytes, str], bool] | None = None,
                   required_independent_organizations: int = 2) -> UnblockAssessment:
    """Resolve blockers only with exact evidence verified by an external trust service."""
    if not isinstance(assessment, BlockAssessment):
        raise ValueError("BlockAssessment required")
    if assessment.problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("unknown problem")
    if (isinstance(required_independent_organizations, bool)
            or not isinstance(required_independent_organizations, int)
            or required_independent_organizations < 2):
        raise ValueError("at least two independent organizations are required")
    rows = tuple(evidence)
    ids, nonces = set(), set()
    for item in rows:
        if not isinstance(item, RemediationEvidence):
            raise ValueError("RemediationEvidence records required")
        item.validate()
        if item.problem_id != assessment.problem_id:
            raise ValueError("cross-problem remediation evidence is not permitted")
        if item.evidence_id in ids or item.nonce in nonces:
            raise ValueError("duplicate evidence ID or replayed nonce")
        ids.add(item.evidence_id)
        nonces.add(item.nonce)

    remediations, remaining, resolved = [], [], []
    for blocker in assessment.blockers:
        matching = [x for x in rows if x.gate_id == blocker.gate_id
                    and x.acceptance_criteria_id == blocker.acceptance_criteria_id]
        verified = []
        for item in matching:
            ok = False
            if trusted_signature_verifier is not None:
                try:
                    ok = bool(trusted_signature_verifier(
                        item.issuer_id, _canonical(item.unsigned_payload()), item.signature))
                except Exception:
                    ok = False
            if ok:
                verified.append(item)
        orgs = {x.organization_id for x in verified}
        gate_blockers = []
        if trusted_signature_verifier is None:
            gate_blockers.append("TRUSTED_EXTERNAL_SIGNATURE_VERIFIER_NOT_CONFIGURED")
        if len(verified) < required_independent_organizations:
            gate_blockers.append("INSUFFICIENT_VERIFIED_REMEDIATION_ATTESTATIONS")
        if len(orgs) < required_independent_organizations:
            gate_blockers.append("INSUFFICIENT_DISTINCT_VERIFIED_ORGANIZATIONS")
        status = "REMEDIATION_ACCEPTED" if not gate_blockers else "REMEDIATION_PENDING"
        remediations.append(GateRemediation(blocker.gate_id,
            blocker.acceptance_criteria_id, tuple(x.evidence_id for x in verified),
            len(orgs), status, tuple(gate_blockers)))
        if not gate_blockers:
            resolved.append(blocker.gate_id)
        else:
            remaining.append(blocker)
    decision = ("REMEDIATION_COMPLETE_REQUIRES_FINAL_REVIEW" if not remaining
                else "BLOCKED_REMEDIATION_IN_PROGRESS")
    return UnblockAssessment(assessment.problem_id, decision, tuple(resolved),
                             tuple(remaining), tuple(remediations))


def evaluate_six_problem_block_control(
    gate_results_by_problem: Mapping[str, Mapping[str, bool | None]]
) -> SixProblemControlReport:
    """Create six dossiers; absent problem inputs are represented as blocked."""
    if not isinstance(gate_results_by_problem, Mapping):
        raise ValueError("gate_results_by_problem must be a mapping")
    unknown = set(gate_results_by_problem) - set(OPEN_PROBLEM_IDS)
    if unknown:
        raise ValueError("unknown problem IDs: " + ",".join(sorted(unknown)))
    assessments = tuple(evaluate_block_gate(pid, gate_results_by_problem.get(pid, {}))
                        for pid in OPEN_PROBLEM_IDS)
    blocked = sum(x.decision == "BLOCKED" for x in assessments)
    eligible = 6 - blocked
    decision = ("SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_EXTERNAL_REVIEW" if blocked == 0
                else "SIX_PROBLEM_PORTFOLIO_BLOCKED_OR_INCOMPLETE")
    payload = {
        "problem_assessments": [asdict(x) for x in assessments],
        "expected_problem_ids": OPEN_PROBLEM_IDS, "covered_problem_ids": OPEN_PROBLEM_IDS,
        "blocked_problem_count": blocked, "eligible_for_external_review_count": eligible,
        "decision": decision, "proof_validity": "NOT_VERIFIED",
        "theorem_resolution": "NOT_ASSESSED", "claim_state_mutated": False,
    }
    return SixProblemControlReport(assessments, OPEN_PROBLEM_IDS, OPEN_PROBLEM_IDS,
        blocked, eligible, decision, _digest(payload))


def validate_six_problem_block_control(report: SixProblemControlReport) -> bool:
    if not isinstance(report, SixProblemControlReport):
        raise ValueError("SixProblemControlReport required")
    if report.expected_problem_ids != OPEN_PROBLEM_IDS or report.covered_problem_ids != OPEN_PROBLEM_IDS:
        raise ValueError("six-problem coverage mismatch")
    if tuple(x.problem_id for x in report.problem_assessments) != OPEN_PROBLEM_IDS:
        raise ValueError("problem order mismatch")
    blocked = sum(x.decision == "BLOCKED" for x in report.problem_assessments)
    if report.blocked_problem_count != blocked or report.eligible_for_external_review_count != 6 - blocked:
        raise ValueError("portfolio counts do not reconcile")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("control report cannot promote proof state")
    payload = {
        "problem_assessments": [asdict(x) for x in report.problem_assessments],
        "expected_problem_ids": report.expected_problem_ids,
        "covered_problem_ids": report.covered_problem_ids,
        "blocked_problem_count": report.blocked_problem_count,
        "eligible_for_external_review_count": report.eligible_for_external_review_count,
        "decision": report.decision, "proof_validity": report.proof_validity,
        "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("report digest mismatch")
    expected = ("SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_EXTERNAL_REVIEW" if blocked == 0
                else "SIX_PROBLEM_PORTFOLIO_BLOCKED_OR_INCOMPLETE")
    if report.decision != expected:
        raise ValueError("portfolio decision mismatch")
    return True
