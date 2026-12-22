"""Cross-reviewer adversarial proof challenge (IMIA Milestone 204).

Records signed, package-bound challenges and independently signed adjudications.
Unresolved challenges block certification handoff. This module does not decide
mathematical truth; it records external review outcomes under an injected trust
service and preserves disagreement as an explicit unresolved state.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Callable, Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_CHALLENGE_TYPES = frozenset({
    "COUNTEREXAMPLE", "REPRODUCTION_DISPUTE", "ASSUMPTION_GAP",
    "PROOF_STEP_OBJECTION", "DEPENDENCY_OBJECTION", "SEMANTIC_MISMATCH",
})
_DECISIONS = frozenset({"UPHELD", "DISMISSED", "INCONCLUSIVE"})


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
class AdversarialChallenge:
    challenge_id: str
    problem_id: str
    package_sha256: str
    challenge_type: str
    claim_or_obligation_id: str
    description: str
    evidence_refs: tuple[str, ...]
    reviewer_id: str
    organization_id: str
    key_id: str
    nonce: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate(self):
        for name in ("challenge_id", "problem_id", "claim_or_obligation_id",
                     "description", "reviewer_id", "organization_id", "key_id",
                     "nonce", "signature"):
            _required(getattr(self, name), name)
        _sha(self.package_sha256, "package_sha256")
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("challenge must reference a canonical open problem")
        if self.challenge_type not in _CHALLENGE_TYPES:
            raise ValueError("unsupported challenge type")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.evidence_refs
        ):
            raise ValueError("evidence_refs must be a tuple of non-empty references")


@dataclass(frozen=True)
class ChallengeAdjudication:
    adjudication_id: str
    challenge_id: str
    problem_id: str
    package_sha256: str
    decision: str
    findings: tuple[str, ...]
    adjudicator_id: str
    organization_id: str
    key_id: str
    nonce: str
    signature: str

    def unsigned_payload(self):
        return {k: v for k, v in asdict(self).items() if k != "signature"}

    def validate(self):
        for name in ("adjudication_id", "challenge_id", "problem_id",
                     "adjudicator_id", "organization_id", "key_id", "nonce",
                     "signature"):
            _required(getattr(self, name), name)
        _sha(self.package_sha256, "package_sha256")
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("adjudication references a non-open problem")
        if self.decision not in _DECISIONS:
            raise ValueError("unsupported adjudication decision")
        if not isinstance(self.findings, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.findings
        ):
            raise ValueError("findings must be a tuple of non-empty strings")
        if self.decision == "DISMISSED" and not self.findings:
            raise ValueError("dismissal requires a documented rationale")
        if self.decision == "UPHELD" and not self.findings:
            raise ValueError("upheld challenge requires documented findings")
        if self.decision == "INCONCLUSIVE" and not self.findings:
            raise ValueError("inconclusive decision requires documented findings")


@dataclass(frozen=True)
class ChallengeAssessment:
    challenge_id: str
    status: str
    verified_challenger: bool
    verified_adjudicator_count: int
    adjudicator_organization_count: int
    decision: str
    findings: tuple[str, ...]
    blockers: tuple[str, ...]


@dataclass(frozen=True)
class AdversarialReviewReport:
    problem_id: str
    package_sha256: str
    assessments: tuple[ChallengeAssessment, ...]
    open_challenge_count: int
    upheld_challenge_count: int
    dismissed_challenge_count: int
    disputed_challenge_count: int
    certification_handoff_allowed: bool
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def assess_adversarial_challenges(
    problem_id: str,
    package_sha256: str,
    challenges: Iterable[AdversarialChallenge],
    adjudications: Iterable[ChallengeAdjudication],
    *,
    trusted_signature_verifier: Callable[[str, bytes, str], bool] | None = None,
    required_adjudicators: int = 2,
) -> AdversarialReviewReport:
    """Assess package-bound challenges; unresolved or upheld objections block handoff."""
    if problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("unknown or non-open problem")
    _sha(package_sha256, "package_sha256")
    if isinstance(required_adjudicators, bool) or not isinstance(required_adjudicators, int) or required_adjudicators < 2:
        raise ValueError("at least two independent adjudicators are required")
    challenge_rows, adjudication_rows = tuple(challenges), tuple(adjudications)
    challenge_ids, reviewer_ids, challenge_nonces = set(), set(), set()
    challenge_status = {}
    for item in challenge_rows:
        if not isinstance(item, AdversarialChallenge):
            raise ValueError("AdversarialChallenge records required")
        item.validate()
        if item.problem_id != problem_id or item.package_sha256 != package_sha256:
            raise ValueError("challenge package/problem binding mismatch")
        if item.challenge_id in challenge_ids or item.reviewer_id in reviewer_ids or item.nonce in challenge_nonces:
            raise ValueError("duplicate challenge ID, reviewer ID, or replayed nonce")
        challenge_ids.add(item.challenge_id)
        reviewer_ids.add(item.reviewer_id)
        challenge_nonces.add(item.nonce)
        verified = False
        if trusted_signature_verifier is not None:
            try:
                verified = bool(trusted_signature_verifier(
                    item.key_id, _canonical(item.unsigned_payload()), item.signature))
            except Exception:
                verified = False
        blockers = []
        if trusted_signature_verifier is None:
            blockers.append("TRUSTED_SIGNATURE_VERIFIER_NOT_CONFIGURED")
        elif not verified:
            blockers.append("CHALLENGER_SIGNATURE_NOT_VERIFIED")
        challenge_status[item.challenge_id] = {
            "challenge": item, "verified": verified, "blockers": blockers,
        }

    seen_adjudication_ids, adjudicator_ids, adjudication_nonces = set(), set(), set()
    by_challenge = {key: [] for key in challenge_ids}
    for item in adjudication_rows:
        if not isinstance(item, ChallengeAdjudication):
            raise ValueError("ChallengeAdjudication records required")
        item.validate()
        if item.challenge_id not in challenge_status:
            raise ValueError("adjudication references an unknown challenge")
        challenge = challenge_status[item.challenge_id]["challenge"]
        if item.problem_id != problem_id or item.package_sha256 != package_sha256:
            raise ValueError("adjudication package/problem binding mismatch")
        if item.challenge_id != challenge.challenge_id:
            raise ValueError("adjudication challenge binding mismatch")
        if item.adjudication_id in seen_adjudication_ids or item.adjudicator_id in adjudicator_ids or item.nonce in adjudication_nonces:
            raise ValueError("duplicate adjudication ID, adjudicator ID, or replayed nonce")
        seen_adjudication_ids.add(item.adjudication_id)
        adjudicator_ids.add(item.adjudicator_id)
        adjudication_nonces.add(item.nonce)
        verified = False
        if trusted_signature_verifier is not None:
            try:
                verified = bool(trusted_signature_verifier(
                    item.key_id, _canonical(item.unsigned_payload()), item.signature))
            except Exception:
                verified = False
        if verified:
            by_challenge[item.challenge_id].append(item)

    assessments = []
    for challenge_id in sorted(challenge_ids):
        state = challenge_status[challenge_id]
        challenge = state["challenge"]
        valid = by_challenge[challenge_id] if state["verified"] else []
        orgs = {x.organization_id for x in valid}
        decisions = {x.decision for x in valid}
        blockers = list(state["blockers"])
        if not state["verified"]:
            status, decision, findings = "UNVERIFIED_CHALLENGE", "INCONCLUSIVE", ()
        elif len(valid) < required_adjudicators:
            blockers.append("INSUFFICIENT_VERIFIED_ADJUDICATORS")
            status, decision, findings = "OPEN", "INCONCLUSIVE", ()
        elif len(orgs) < required_adjudicators:
            blockers.append("INSUFFICIENT_INDEPENDENT_ADJUDICATOR_ORGANIZATIONS")
            status, decision, findings = "OPEN", "INCONCLUSIVE", ()
        elif len(decisions) != 1:
            blockers.append("CROSS_REVIEWER_DISAGREEMENT")
            status, decision, findings = "DISPUTED", "INCONCLUSIVE", tuple(
                f"{x.adjudicator_id}:{x.decision}" for x in valid)
        else:
            decision = next(iter(decisions))
            findings = tuple(f"{x.adjudicator_id}:{finding}"
                             for x in valid for finding in x.findings)
            if decision == "UPHELD":
                status = "UPHELD"
                blockers.append("ADVERSARIAL_CHALLENGE_UPHELD")
            elif decision == "DISMISSED":
                status = "DISMISSED"
            else:
                status = "DISPUTED"
                blockers.append("ADJUDICATION_INCONCLUSIVE")
        assessments.append(ChallengeAssessment(
            challenge_id, status, state["verified"], len(valid), len(orgs),
            decision, findings, tuple(blockers)))
    open_count = sum(x.status in {"OPEN", "UNVERIFIED_CHALLENGE"} for x in assessments)
    upheld = sum(x.status == "UPHELD" for x in assessments)
    dismissed = sum(x.status == "DISMISSED" for x in assessments)
    disputed = sum(x.status == "DISPUTED" for x in assessments)
    allowed = open_count == 0 and upheld == 0 and disputed == 0
    decision = ("ADVERSARIAL_REVIEW_CLEAR_REQUIRES_FINAL_EXTERNAL_CERTIFICATION"
                if allowed else "CERTIFICATION_HANDOFF_BLOCKED_BY_ADVERSARIAL_REVIEW")
    payload = {
        "problem_id": problem_id, "package_sha256": package_sha256,
        "assessments": [asdict(x) for x in assessments],
        "open_challenge_count": open_count, "upheld_challenge_count": upheld,
        "dismissed_challenge_count": dismissed, "disputed_challenge_count": disputed,
        "certification_handoff_allowed": allowed, "decision": decision,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return AdversarialReviewReport(
        problem_id, package_sha256, tuple(assessments), open_count, upheld,
        dismissed, disputed, allowed, decision, _digest(payload))


def validate_adversarial_review_report(report: AdversarialReviewReport) -> bool:
    if not isinstance(report, AdversarialReviewReport):
        raise ValueError("AdversarialReviewReport required")
    if (report.proof_validity, report.theorem_resolution, report.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("adversarial review cannot promote proof state")
    if report.open_challenge_count != sum(
        x.status in {"OPEN", "UNVERIFIED_CHALLENGE"} for x in report.assessments):
        raise ValueError("open challenge count mismatch")
    if report.upheld_challenge_count != sum(x.status == "UPHELD" for x in report.assessments):
        raise ValueError("upheld challenge count mismatch")
    if report.dismissed_challenge_count != sum(x.status == "DISMISSED" for x in report.assessments):
        raise ValueError("dismissed challenge count mismatch")
    if report.disputed_challenge_count != sum(x.status == "DISPUTED" for x in report.assessments):
        raise ValueError("disputed challenge count mismatch")
    allowed = (report.open_challenge_count == 0 and report.upheld_challenge_count == 0
               and report.disputed_challenge_count == 0)
    if report.certification_handoff_allowed != allowed:
        raise ValueError("handoff decision conflicts with challenge states")
    expected = ("ADVERSARIAL_REVIEW_CLEAR_REQUIRES_FINAL_EXTERNAL_CERTIFICATION"
                if allowed else "CERTIFICATION_HANDOFF_BLOCKED_BY_ADVERSARIAL_REVIEW")
    if report.decision != expected:
        raise ValueError("report decision mismatch")
    payload = {
        "problem_id": report.problem_id, "package_sha256": report.package_sha256,
        "assessments": [asdict(x) for x in report.assessments],
        "open_challenge_count": report.open_challenge_count,
        "upheld_challenge_count": report.upheld_challenge_count,
        "dismissed_challenge_count": report.dismissed_challenge_count,
        "disputed_challenge_count": report.disputed_challenge_count,
        "certification_handoff_allowed": report.certification_handoff_allowed,
        "decision": report.decision, "proof_validity": report.proof_validity,
        "theorem_resolution": report.theorem_resolution,
        "claim_state_mutated": report.claim_state_mutated,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("report digest mismatch")
    return True
