"""IMIA Milestone 216: evidence-aware scientific gap intake and prioritization.

Scores order proposed investigations; they do not establish truth, novelty, or impact.
Hard blockers prevent scheduling until independently cleared. All inputs are explicit,
validated, and content-addressed for auditability.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from imia.science_portfolio_campaign_215 import SCIENCE_DOMAINS

DIMENSION_WEIGHTS = {
    "significance": 0.25,
    "uncertainty": 0.20,
    "evidence_gap": 0.20,
    "tractability": 0.15,
    "feasibility": 0.15,
    "urgency": 0.05,
}
SCORE_MIN = 0
SCORE_MAX = 5
GAP_STATES = frozenset({"PROPOSED", "UNDER_REVIEW", "ACCEPTED_FOR_STUDY",
                        "DEFERRED", "REJECTED", "CLOSED"})
EVIDENCE_QUALITIES = frozenset({"UNASSESSED", "LOW", "MODERATE", "HIGH"})
DEFAULT_REQUIRED_SAFEGUARDS = (
    "source_provenance", "falsifiable_question", "domain_expert_review",
    "methods_and_limitations",
)


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _slug(value: str, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,79}", value):
        raise ValueError(f"{field} must be a lowercase slug")
    return value


def _score(value: int, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not SCORE_MIN <= value <= SCORE_MAX:
        raise ValueError(f"{field} must be an integer from 0 through 5")


@dataclass(frozen=True)
class ScientificGap:
    gap_id: str
    domain_id: str
    discipline_id: str
    title: str
    gap_statement: str
    research_question: str
    significance: int
    uncertainty: int
    evidence_gap: int
    tractability: int
    feasibility: int
    urgency: int
    evidence_quality: str
    evidence_refs: tuple[str, ...]
    assumptions: tuple[str, ...]
    blockers: tuple[str, ...]
    safeguards: tuple[str, ...]
    state: str
    priority_score: float
    eligible_for_scheduling: bool
    gap_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "gap_sha256"}

    def validate(self) -> "ScientificGap":
        _slug(self.gap_id, "gap_id")
        if self.domain_id not in SCIENCE_DOMAINS:
            raise ValueError("unregistered science domain")
        if self.discipline_id not in SCIENCE_DOMAINS[self.domain_id]:
            raise ValueError("discipline is not registered under the selected domain")
        for name in DIMENSION_WEIGHTS:
            _score(getattr(self, name), name)
        if self.evidence_quality not in EVIDENCE_QUALITIES:
            raise ValueError("unsupported evidence quality")
        if self.state not in GAP_STATES:
            raise ValueError("unsupported gap state")
        if not all(isinstance(x, str) and x.strip() for x in
                   (self.title, self.gap_statement, self.research_question)):
            raise ValueError("title, gap statement, and research question are required")
        if any(not isinstance(x, str) or not x.strip() for x in
               self.evidence_refs + self.assumptions + self.blockers + self.safeguards):
            raise ValueError("references, assumptions, blockers, and safeguards must be non-empty strings")
        expected = calculate_priority({
            name: getattr(self, name) for name in DIMENSION_WEIGHTS
        })
        if abs(self.priority_score - expected) > 1e-9:
            raise ValueError("priority score does not match declared scoring model")
        if self.eligible_for_scheduling != (not self.blockers and self.state == "ACCEPTED_FOR_STUDY"):
            raise ValueError("scheduling eligibility requires accepted state and no open blockers")
        if self.gap_sha256 != _digest(self.payload()):
            raise ValueError("gap digest mismatch")
        return self


def calculate_priority(scores: dict[str, int]) -> float:
    """Weighted 0-100 investigation-priority score; not a probability or truth score."""
    if set(scores) != set(DIMENSION_WEIGHTS):
        raise ValueError("scores must contain exactly the six registered dimensions")
    for key, value in scores.items():
        _score(value, key)
    weighted = sum(scores[key] * weight for key, weight in DIMENSION_WEIGHTS.items())
    return round(weighted / SCORE_MAX * 100.0, 2)


def register_gap(
    *,
    gap_id: str,
    domain_id: str,
    discipline_id: str,
    title: str,
    gap_statement: str,
    research_question: str,
    significance: int,
    uncertainty: int,
    evidence_gap: int,
    tractability: int,
    feasibility: int,
    urgency: int,
    evidence_quality: str = "UNASSESSED",
    evidence_refs: Iterable[str] = (),
    assumptions: Iterable[str] = (),
    blockers: Iterable[str] = (),
    safeguards: Iterable[str] = DEFAULT_REQUIRED_SAFEGUARDS,
    state: str = "PROPOSED",
) -> ScientificGap:
    """Register a proposed gap without claiming the literature or experiments were reviewed."""
    values = dict(
        gap_id=gap_id, domain_id=domain_id, discipline_id=discipline_id,
        title=title, gap_statement=gap_statement, research_question=research_question,
        significance=significance, uncertainty=uncertainty, evidence_gap=evidence_gap,
        tractability=tractability, feasibility=feasibility, urgency=urgency,
        evidence_quality=evidence_quality, evidence_refs=tuple(evidence_refs),
        assumptions=tuple(assumptions), blockers=tuple(blockers),
        safeguards=tuple(safeguards), state=state,
    )
    score = calculate_priority({key: values[key] for key in DIMENSION_WEIGHTS})
    eligible = not values["blockers"] and state == "ACCEPTED_FOR_STUDY"
    payload = {**values, "priority_score": score, "eligible_for_scheduling": eligible}
    gap = ScientificGap(**payload, gap_sha256=_digest(payload))
    return gap.validate()


def prioritize_gaps(gaps: Iterable[ScientificGap]) -> dict:
    """Return deterministic ranking, preserving blockers and provenance metadata."""
    items = tuple(g.validate() for g in gaps)
    ids = [g.gap_id for g in items]
    if len(ids) != len(set(ids)):
        raise ValueError("gap identifiers must be unique within a ranking")
    ranked = sorted(items, key=lambda g: (
        not g.eligible_for_scheduling, -g.priority_score, g.gap_id
    ))
    return {
        "scoring_model": "weighted_investigation_priority_v1",
        "score_interpretation": "0-100 scheduling priority; not probability, truth, novelty, or proof",
        "gap_count": len(ranked),
        "eligible_count": sum(g.eligible_for_scheduling for g in ranked),
        "blocked_or_unaccepted_count": sum(not g.eligible_for_scheduling for g in ranked),
        "ranking": [
            {
                "rank": index, "gap_id": gap.gap_id,
                "domain_id": gap.domain_id, "discipline_id": gap.discipline_id,
                "title": gap.title, "priority_score": gap.priority_score,
                "state": gap.state, "eligible_for_scheduling": gap.eligible_for_scheduling,
                "blockers": list(gap.blockers), "evidence_quality": gap.evidence_quality,
                "evidence_refs": list(gap.evidence_refs), "gap_sha256": gap.gap_sha256,
            }
            for index, gap in enumerate(ranked, start=1)
        ],
        "research_executed": False,
        "findings_claimed": False,
        "proof_validity": "NOT_VERIFIED",
        "scientific_acceptance": "NOT_ASSESSED",
    }


def validate_ranking(report: dict) -> bool:
    """Check report integrity invariants; caller should retain original gap records too."""
    if report.get("scoring_model") != "weighted_investigation_priority_v1":
        raise ValueError("unknown scoring model")
    rows = report.get("ranking")
    if not isinstance(rows, list) or report.get("gap_count") != len(rows):
        raise ValueError("ranking count mismatch")
    if report.get("eligible_count") != sum(bool(x["eligible_for_scheduling"]) for x in rows):
        raise ValueError("eligible count mismatch")
    if report.get("research_executed") is not False or report.get("findings_claimed") is not False:
        raise ValueError("priority report cannot claim research execution or findings")
    ids = [x["gap_id"] for x in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate gap identifier")
    return True
