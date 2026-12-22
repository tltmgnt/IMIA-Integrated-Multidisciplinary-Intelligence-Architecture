"""IMIA Milestone 217: cross-disciplinary discovery candidates.

This module compares explicitly supplied research-gap descriptors. It does not infer
scientific equivalence from words, establish transferability, or execute experiments.
A connection score prioritizes human review; it is not evidence of a true relationship.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from imia.scientific_gap_intake_216 import ScientificGap\nfrom imia.science_portfolio_campaign_215 import SCIENCE_DOMAINS

DESCRIPTOR_FIELDS = ("shared_structures", "candidate_mechanisms", "methods", "variables")
FIELD_WEIGHTS = {
    "shared_structures": 0.35,
    "candidate_mechanisms": 0.30,
    "methods": 0.20,
    "variables": 0.15,
}
CONNECTION_STATES = frozenset({
    "CANDIDATE", "UNDER_REVIEW", "SUPPORTED_FOR_TESTING",
    "REJECTED", "INCONCLUSIVE",
})


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _slug(value: str, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,99}", value):
        raise ValueError(f"{field} must be a lowercase slug")
    return value


def _tokens(values: Iterable[str], field: str) -> tuple[str, ...]:
    result = tuple(sorted(set(values)))
    if not result or any(not isinstance(x, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9_.:-]{1,79}", x) for x in result):
        raise ValueError(f"{field} must contain one or more normalized identifiers")
    return result


def _overlap(left: tuple[str, ...], right: tuple[str, ...]) -> float:
    a, b = set(left), set(right)
    return len(a & b) / len(a | b) if a or b else 0.0


@dataclass(frozen=True)
class GapDescriptor:
    gap_id: str
    domain_id: str
    discipline_id: str
    shared_structures: tuple[str, ...]
    candidate_mechanisms: tuple[str, ...]
    methods: tuple[str, ...]
    variables: tuple[str, ...]

    def validate(self) -> "GapDescriptor":
        _slug(self.gap_id, "gap_id")
        for field in DESCRIPTOR_FIELDS:
            _tokens(getattr(self, field), field)
        return self


@dataclass(frozen=True)
class CrossDisciplinaryConnection:
    connection_id: str
    left_gap_id: str
    right_gap_id: str
    left_domain_id: str
    right_domain_id: str
    overlap_by_dimension: tuple[tuple[str, float], ...]
    connection_score: float
    candidate_transfer_question: str
    falsifiable_prediction: str
    transfer_assumptions: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    unresolved_risks: tuple[str, ...]
    required_reviews: tuple[str, ...]
    review_receipts: tuple[str, ...]
    state: str
    eligible_for_experiment_design: bool
    connection_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "connection_sha256"}

    def validate(self) -> "CrossDisciplinaryConnection":
        _slug(self.connection_id, "connection_id")
        if self.left_gap_id == self.right_gap_id:
            raise ValueError("connection must link two distinct gaps")
        if self.left_domain_id == self.right_domain_id:
            raise ValueError("cross-disciplinary connection requires distinct domains")
        if self.state not in CONNECTION_STATES:
            raise ValueError("unsupported connection state")
        if not self.candidate_transfer_question.strip() or not self.falsifiable_prediction.strip():
            raise ValueError("transfer question and falsifiable prediction are required")
        if not self.transfer_assumptions or not self.evidence_refs:
            raise ValueError("assumptions and evidence references must be recorded")
        if self.state == "SUPPORTED_FOR_TESTING":
            organizations = {receipt.split(":", 1)[0] for receipt in self.review_receipts}
            if len(self.review_receipts) < 2 or len(organizations) < 2:
                raise ValueError("supported state requires review receipts from at least two distinct organizations")
        if not self.required_reviews:
            raise ValueError("at least one required review must be declared")
        scores = dict(self.overlap_by_dimension)
        if tuple(scores) != tuple(FIELD_WEIGHTS):
            raise ValueError("overlap dimensions must match the versioned schema and order")
        if any(not 0.0 <= x <= 1.0 for x in scores.values()):
            raise ValueError("overlap values must be within [0, 1]")
        expected = round(sum(scores[k] * FIELD_WEIGHTS[k] for k in FIELD_WEIGHTS) * 100, 2)
        if abs(expected - self.connection_score) > 1e-9:
            raise ValueError("connection score does not match overlap model")
        eligible = self.state == "SUPPORTED_FOR_TESTING" and not self.unresolved_risks
        if self.eligible_for_experiment_design != eligible:
            raise ValueError("experiment-design eligibility requires supported state and no unresolved risks")
        if self.connection_sha256 != _digest(self.payload()):
            raise ValueError("connection digest mismatch")
        return self


def describe_gap(
    gap: ScientificGap, *,
    shared_structures: Iterable[str],
    candidate_mechanisms: Iterable[str],
    methods: Iterable[str],
    variables: Iterable[str],
) -> GapDescriptor:
    """Attach normalized, human-curated descriptors to a registered gap."""
    gap.validate()
    return GapDescriptor(
        gap_id=gap.gap_id, domain_id=gap.domain_id, discipline_id=gap.discipline_id,
        shared_structures=_tokens(shared_structures, "shared_structures"),
        candidate_mechanisms=_tokens(candidate_mechanisms, "candidate_mechanisms"),
        methods=_tokens(methods, "methods"),
        variables=_tokens(variables, "variables"),
    ).validate()


def discover_connection(
    left: GapDescriptor,
    right: GapDescriptor,
    *,
    connection_id: str,
    candidate_transfer_question: str,
    falsifiable_prediction: str,
    transfer_assumptions: Iterable[str],
    evidence_refs: Iterable[str],
    unresolved_risks: Iterable[str],
    required_reviews: Iterable[str] = ("independent_domain_experts", "methods_review"),
    state: str = "CANDIDATE",
    review_receipts: Iterable[str] = (),
) -> CrossDisciplinaryConnection:
    """Create a reviewable candidate link from explicit descriptors and human rationale."""
    left.validate()
    right.validate()
    if left.gap_id == right.gap_id:
        raise ValueError("cannot connect a gap to itself")
    if left.domain_id == right.domain_id:
        raise ValueError("domains must differ for cross-disciplinary discovery")
    overlaps = tuple(
        (field, _overlap(getattr(left, field), getattr(right, field)))
        for field in FIELD_WEIGHTS
    )
    score = round(sum(value * FIELD_WEIGHTS[field] for field, value in overlaps) * 100, 2)
    assumptions = _tokens(transfer_assumptions, "transfer_assumptions")
    refs = _tokens(evidence_refs, "evidence_refs")
    risks = tuple(sorted(set(unresolved_risks)))
    if any(not isinstance(x, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.:-]{1,99}", x) for x in risks):
        raise ValueError("unresolved risks must be normalized identifiers")
    reviews = _tokens(required_reviews, "required_reviews")
    receipts = tuple(sorted(set(review_receipts)))
    if any(not isinstance(x, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,49}:[a-z0-9][a-z0-9_.:-]{1,99}", x) for x in receipts):
        raise ValueError("review receipts must use organization:receipt-id format")
    eligible = state == "SUPPORTED_FOR_TESTING" and not risks
    payload = dict(
        connection_id=connection_id, left_gap_id=left.gap_id, right_gap_id=right.gap_id,
        left_domain_id=left.domain_id, right_domain_id=right.domain_id,
        overlap_by_dimension=overlaps, connection_score=score,
        candidate_transfer_question=candidate_transfer_question,
        falsifiable_prediction=falsifiable_prediction,
        transfer_assumptions=assumptions, evidence_refs=refs,
        unresolved_risks=risks, required_reviews=reviews, review_receipts=receipts, state=state,
        eligible_for_experiment_design=eligible,
    )
    connection = CrossDisciplinaryConnection(**payload, connection_sha256=_digest(payload))
    return connection.validate()


def rank_connections(connections: Iterable[CrossDisciplinaryConnection]) -> dict:
    """Rank candidate links for review, not by asserted scientific validity."""
    items = tuple(c.validate() for c in connections)
    ids = [c.connection_id for c in items]
    if len(ids) != len(set(ids)):
        raise ValueError("connection identifiers must be unique")
    ranked = sorted(items, key=lambda c: (
        c.state != "SUPPORTED_FOR_TESTING", -c.connection_score, c.connection_id
    ))
    return {
        "ranking_model": "explicit_descriptor_overlap_v1",
        "score_interpretation": "review-priority heuristic, not transferability or truth",
        "connection_count": len(ranked),
        "ranking": [{
            "rank": i, "connection_id": c.connection_id,
            "left_gap_id": c.left_gap_id, "right_gap_id": c.right_gap_id,
            "left_domain_id": c.left_domain_id, "right_domain_id": c.right_domain_id,
            "connection_score": c.connection_score, "state": c.state,
            "eligible_for_experiment_design": c.eligible_for_experiment_design,
            "unresolved_risks": list(c.unresolved_risks),
            "required_reviews": list(c.required_reviews),
            "connection_sha256": c.connection_sha256,
        } for i, c in enumerate(ranked, 1)],
        "research_executed": False,
        "transferability_established": False,
        "scientific_discovery_claimed": False,
    }


def validate_connection_report(report: dict) -> bool:
    if report.get("ranking_model") != "explicit_descriptor_overlap_v1":
        raise ValueError("unknown ranking model")
    rows = report.get("ranking")
    if not isinstance(rows, list) or report.get("connection_count") != len(rows):
        raise ValueError("connection count mismatch")
    ids = [x["connection_id"] for x in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate connection identifier")
    if report.get("research_executed") is not False:
        raise ValueError("candidate discovery cannot claim execution")
    if report.get("transferability_established") is not False:
        raise ValueError("descriptor overlap cannot establish transferability")
    if report.get("scientific_discovery_claimed") is not False:
        raise ValueError("candidate connection cannot claim a discovery")
    return True
