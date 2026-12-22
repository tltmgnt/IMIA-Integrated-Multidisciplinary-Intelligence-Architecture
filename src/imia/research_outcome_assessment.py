"""Evidence-bound classification of mathematical research outcomes.

Classifications describe the kind of submitted research artifact, not truth,
novelty, or theorem acceptance. All evidence is caller-supplied and digest-bound.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

OUTCOME_TYPES = frozenset({
    "CONJECTURE_CANDIDATE", "LEMMA_CANDIDATE", "COUNTEREXAMPLE",
    "COMPUTATIONAL_DISCOVERY", "FORMAL_RESULT", "INDEPENDENTLY_VALIDATED_CONTRIBUTION",
})
NOVELTY_CLASSES = frozenset({
    "NOVELTY_UNASSESSED", "POTENTIALLY_NOVEL", "KNOWN_OR_DUPLICATE",
    "CONFLICTING_EVIDENCE",
})
EVIDENCE_CLASSES = frozenset({
    "PROPOSED", "COMPUTATION_RECORDED", "FORMAL_EVIDENCE_RECORDED",
    "INDEPENDENT_REVIEW_RECORDED", "INDEPENDENT_REPRODUCTION_RECORDED",
})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value: object, name: str, optional: bool = False) -> None:
    if optional and value == "":
        return
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class ResearchOutcomeEvidence:
    outcome_id: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    candidate_id: str
    outcome_type: str
    description: str
    evidence_class: str = "PROPOSED"
    computational_result_sha256: str = ""
    formal_certificate_sha256: str = ""
    authenticated_attestation_sha256: str = ""
    independent_replay_sha256: str = ""
    proof_integrity_report_sha256: str = ""
    independent_review_report_sha256: str = ""
    reproduction_report_sha256: str = ""
    novelty_class: str = "NOVELTY_UNASSESSED"
    novelty_corpus_sha256: str = ""
    novelty_search_coverage: str = ""
    record_sha256: str = ""

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self) -> None:
        for field in ("outcome_id", "problem_id", "statement_id", "candidate_id", "description"):
            _required(getattr(self, field), field)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        _sha(self.statement_sha256, "statement_sha256")
        _sha(self.source_sha256, "source_sha256")
        for field in ("computational_result_sha256", "formal_certificate_sha256",
                      "authenticated_attestation_sha256", "independent_replay_sha256",
                      "proof_integrity_report_sha256", "independent_review_report_sha256",
                      "reproduction_report_sha256", "novelty_corpus_sha256"):
            _sha(getattr(self, field), field, optional=True)
        if self.outcome_type not in OUTCOME_TYPES:
            raise ValueError("unsupported outcome_type")
        if self.novelty_class not in NOVELTY_CLASSES:
            raise ValueError("unsupported novelty_class")
        if self.evidence_class not in EVIDENCE_CLASSES:
            raise ValueError("unsupported evidence_class")
        if self.novelty_class != "NOVELTY_UNASSESSED":
            _sha(self.novelty_corpus_sha256, "novelty_corpus_sha256")
            _required(self.novelty_search_coverage, "novelty_search_coverage")
        if self.outcome_type == "COMPUTATIONAL_DISCOVERY" and not self.computational_result_sha256:
            raise ValueError("computational discovery requires a result digest")
        if self.outcome_type in {"FORMAL_RESULT", "INDEPENDENTLY_VALIDATED_CONTRIBUTION"}:
            required = ("formal_certificate_sha256", "authenticated_attestation_sha256",
                        "independent_replay_sha256", "proof_integrity_report_sha256")
            if any(not getattr(self, field) for field in required):
                raise ValueError("formal result requires certificate, authenticated attestation, independent replay, and proof-integrity evidence digests")
        if self.outcome_type == "INDEPENDENTLY_VALIDATED_CONTRIBUTION":
            if not self.independent_review_report_sha256 or not self.reproduction_report_sha256:
                raise ValueError("independently validated contribution requires review and reproduction report digests")
        if not self.record_sha256 or self.record_sha256 != _digest(self.payload()):
            raise ValueError("research outcome record digest mismatch")


@dataclass(frozen=True)
class ResearchOutcomeAssessment:
    outcome_id: str
    problem_id: str
    candidate_id: str
    outcome_type: str
    evidence_class: str
    novelty_class: str
    novelty_corpus_sha256: str
    limitations: tuple[str, ...]
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False
    assessment_sha256: str = ""


@dataclass(frozen=True)
class ResearchOutcomeReport:
    assessment_id: str
    assessments: tuple[ResearchOutcomeAssessment, ...]
    outcome_count: int
    counts_by_type: tuple[tuple[str, int], ...]
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def create_research_outcome_evidence(**values: object) -> ResearchOutcomeEvidence:
    item = ResearchOutcomeEvidence(**values, record_sha256="")
    result = ResearchOutcomeEvidence(**{**item.payload(), "record_sha256": _digest(item.payload())})
    result.validate()
    return result


def assess_research_outcomes(
    assessment_id: str, outcomes: Iterable[ResearchOutcomeEvidence],
) -> ResearchOutcomeReport:
    _required(assessment_id, "assessment_id")
    items = tuple(outcomes)
    if not items:
        raise ValueError("at least one research outcome is required")
    ids = set()
    assessments = []
    for item in items:
        if not isinstance(item, ResearchOutcomeEvidence):
            raise ValueError("outcomes must contain ResearchOutcomeEvidence")
        item.validate()
        if item.outcome_id in ids:
            raise ValueError("duplicate outcome_id")
        ids.add(item.outcome_id)
        limitations = [
            "Classification is based on submitted metadata and does not establish mathematical truth.",
            "Novelty is not globally established; any novelty label is limited to the declared corpus and search coverage.",
            "Formal evidence digests are references to supplied records, not independent re-execution by this assessor.",
        ]
        if item.outcome_type in {"FORMAL_RESULT", "INDEPENDENTLY_VALIDATED_CONTRIBUTION"}:
            limitations.append("Formal evidence is recorded for audit/review; proof_validity remains NOT_VERIFIED.")
        if item.outcome_type == "INDEPENDENTLY_VALIDATED_CONTRIBUTION":
            limitations.append("Independent review/reproduction reports must be validated by their own trust and exact-binding gates.")
        provisional = ResearchOutcomeAssessment(
            outcome_id=item.outcome_id, problem_id=item.problem_id,
            candidate_id=item.candidate_id, outcome_type=item.outcome_type,
            evidence_class=item.evidence_class, novelty_class=item.novelty_class,
            novelty_corpus_sha256=item.novelty_corpus_sha256,
            limitations=tuple(limitations),
        )
        assessments.append(ResearchOutcomeAssessment(
            **{**asdict(provisional), "assessment_sha256": _digest(asdict(provisional))}
        ))
    rows = tuple(assessments)
    counts = tuple((kind, sum(x.outcome_type == kind for x in rows))
                   for kind in sorted(OUTCOME_TYPES))
    payload = {
        "assessment_id": assessment_id,
        "assessments": [asdict(x) for x in rows],
        "outcome_count": len(rows), "counts_by_type": [list(x) for x in counts],
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return ResearchOutcomeReport(
        assessment_id=assessment_id, assessments=rows, outcome_count=len(rows),
        counts_by_type=counts, report_sha256=_digest(payload),
    )


def validate_research_outcome_report(report: ResearchOutcomeReport) -> None:
    if not isinstance(report, ResearchOutcomeReport):
        raise ValueError("ResearchOutcomeReport required")
    if report.outcome_count != len(report.assessments) or not report.assessments:
        raise ValueError("outcome count mismatch")
    if report.proof_validity != "NOT_VERIFIED" or report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("outcome assessment cannot promote proof validity or mutate claims")
    ids = set()
    for item in report.assessments:
        if item.outcome_id in ids:
            raise ValueError("duplicate outcome_id")
        ids.add(item.outcome_id)
        if item.proof_validity != "NOT_VERIFIED" or item.theorem_resolution != "NOT_ASSESSED" or item.claim_state_mutated:
            raise ValueError("assessment violates proof-state invariants")
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("assessment digest mismatch")
    expected_counts = tuple((kind, sum(x.outcome_type == kind for x in report.assessments))
                            for kind in sorted(OUTCOME_TYPES))
    if report.counts_by_type != expected_counts:
        raise ValueError("outcome type counts mismatch")
    payload = {
        "assessment_id": report.assessment_id,
        "assessments": [asdict(x) for x in report.assessments],
        "outcome_count": report.outcome_count,
        "counts_by_type": [list(x) for x in report.counts_by_type],
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    if _digest(payload) != report.report_sha256:
        raise ValueError("research outcome report digest mismatch")
