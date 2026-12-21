"""Explicit evidence-to-claim assessment; metadata is not proof of truth."""
from dataclasses import dataclass
from imia.evidence import EvidenceRecord


@dataclass(frozen=True)
class Assessment:
    claim_id: str
    evidence_id: str
    reviewer: str
    relation: str
    rationale: str


@dataclass(frozen=True)
class AssessmentResult:
    claim_id: str
    status: str
    evidence_digests: tuple[tuple[str, str], ...]
    assessments: tuple[Assessment, ...]
    deficiencies: tuple[str, ...]


def assess(claim_id: str, author: str, records: list[EvidenceRecord],
           assessments: list[Assessment]) -> AssessmentResult:
    """Aggregate explicit independent reviews, without promoting a TECT-X claim.

    Reviewer identity is caller supplied, not authenticated. A supported result
    requires at least one supporting review and no contradicting review.
    """
    if not claim_id.strip() or not author.strip():
        raise ValueError("claim and author required")
    by_id = {}
    for record in records:
        if record.validate() or record.evidence_id in by_id:
            raise ValueError("invalid or duplicate evidence")
        by_id[record.evidence_id] = record
    seen = set()
    relations = set()
    for a in assessments:
        if (a.claim_id != claim_id or a.evidence_id not in by_id
                or not a.reviewer.strip() or a.reviewer.strip() == author.strip()
                or not a.rationale.strip()
                or a.relation not in {"supports", "contradicts", "irrelevant", "uncertain"}):
            raise ValueError("invalid or non-independent assessment")
        key = (a.evidence_id, a.reviewer.strip())
        if key in seen:
            raise ValueError("duplicate assessment")
        seen.add(key)
        relations.add(a.relation)
    deficiencies = []
    if "supports" not in relations:
        deficiencies.append("no supporting review")
    if "contradicts" in relations:
        deficiencies.append("contradictory evidence requires resolution")
    if "uncertain" in relations:
        deficiencies.append("uncertain evidence requires review")
    if set(by_id) - {a.evidence_id for a in assessments}:
        deficiencies.append("unreviewed evidence")
    if "contradicts" in relations:
        status = "contested"
    elif deficiencies:
        status = "inconclusive"
    else:
        status = "supported"
    return AssessmentResult(claim_id, status,
        tuple(sorted((k, v.digest()) for k, v in by_id.items())),
        tuple(assessments), tuple(deficiencies))
