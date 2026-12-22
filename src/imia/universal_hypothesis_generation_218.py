"""IMIA Milestone 218: evidence-bounded hypothesis and opportunity generation.

This module synthesizes explicitly supplied, validated research records into candidate
hypotheses. It does not autonomously discover facts, establish novelty or causality,
run experiments, or promote scientific claims. Every candidate remains review-gated.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable, Mapping

from imia.science_portfolio_campaign_215 import SCIENCE_DOMAINS
from imia.scientific_gap_intake_216 import ScientificGap
from imia.cross_disciplinary_discovery_217 import CrossDisciplinaryConnection

HYPOTHESIS_WEIGHTS = {
    "significance": 0.25,
    "falsifiability": 0.20,
    "evidence_readiness": 0.15,
    "cross_domain_leverage": 0.15,
    "tractability": 0.15,
    "uncertainty_reduction": 0.10,
}
SCORE_FIELDS = tuple(HYPOTHESIS_WEIGHTS)
HYPOTHESIS_STATES = frozenset({"CANDIDATE", "UNDER_HUMAN_REVIEW", "REJECTED", "INCONCLUSIVE"})
OPPORTUNITY_SCHEMA = "imia_research_opportunity_v1"


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _slug(value: str, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,99}", value):
        raise ValueError(f"{field} must be a lowercase slug")
    return value


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text")
    return value.strip()


def _ids(values: Iterable[str], field: str, *, allow_empty: bool = False) -> tuple[str, ...]:
    result = tuple(sorted(set(values)))
    if not allow_empty and not result:
        raise ValueError(f"{field} must contain at least one identifier")
    for value in result:
        _slug(value, field)
    return result


def _score(value: int, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 5:
        raise ValueError(f"{field} must be an integer from 0 through 5")


def calculate_hypothesis_priority(scores: Mapping[str, int]) -> float:
    """Weighted 0-100 review priority; not probability, truth, or expected impact."""
    if set(scores) != set(SCORE_FIELDS):
        raise ValueError("scores must contain exactly the six registered dimensions")
    for key in SCORE_FIELDS:
        _score(scores[key], key)
    return round(sum(scores[k] * HYPOTHESIS_WEIGHTS[k] for k in SCORE_FIELDS) / 5 * 100, 2)


@dataclass(frozen=True)
class ResearchOpportunity:
    opportunity_id: str
    gap_ids: tuple[str, ...]
    connection_ids: tuple[str, ...]
    proposed_mechanism: str
    assumptions: tuple[str, ...]
    predicted_observations: tuple[str, ...]
    rejection_conditions: tuple[str, ...]
    proposed_experiment: str
    evidence_deficiencies: tuple[str, ...]
    failed_research_refs: tuple[str, ...]
    inconclusive_research_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...]
    competing_explanations: tuple[str, ...]
    significance: int
    falsifiability: int
    evidence_readiness: int
    cross_domain_leverage: int
    tractability: int
    uncertainty_reduction: int
    opportunity_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "opportunity_sha256"}

    def validate(self, gaps: Mapping[str, ScientificGap],
                 connections: Mapping[str, CrossDisciplinaryConnection]) -> "ResearchOpportunity":
        _slug(self.opportunity_id, "opportunity_id")
        if not self.gap_ids or any(x not in gaps for x in self.gap_ids):
            raise ValueError("opportunity must reference registered gaps")
        if any(x not in connections for x in self.connection_ids):
            raise ValueError("opportunity references an unknown cross-domain connection")
        for gap in gaps.values():
            gap.validate()
        for connection in connections.values():
            connection.validate()
        if len(self.gap_ids) > 1:
            domains = {gaps[x].domain_id for x in self.gap_ids}
            if len(domains) > 1 and not self.connection_ids:
                raise ValueError("cross-domain opportunities require a registered connection")
        _text(self.proposed_mechanism, "proposed_mechanism")
        _text(self.proposed_experiment, "proposed_experiment")
        for field in ("assumptions", "predicted_observations", "rejection_conditions",
                      "evidence_deficiencies", "failed_research_refs",
                      "inconclusive_research_refs", "counterexample_refs",
                      "competing_explanations"):
            values = getattr(self, field)
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{field} entries must be non-empty text")
        if not self.assumptions or not self.predicted_observations or not self.rejection_conditions:
            raise ValueError("assumptions, predicted observations, and rejection conditions are required")
        if not self.competing_explanations:
            raise ValueError("at least one competing explanation must be recorded")
        for field in SCORE_FIELDS:
            _score(getattr(self, field), field)
        if self.opportunity_sha256 != _digest(self.payload()):
            raise ValueError("opportunity digest mismatch")
        return self


@dataclass(frozen=True)
class CandidateHypothesis:
    hypothesis_id: str
    opportunity_id: str
    domain_ids: tuple[str, ...]
    discipline_ids: tuple[str, ...]
    gap_ids: tuple[str, ...]
    connection_ids: tuple[str, ...]
    hypothesis_statement: str
    proposed_mechanism: str
    assumptions: tuple[str, ...]
    predicted_observations: tuple[str, ...]
    rejection_conditions: tuple[str, ...]
    proposed_experiment: str
    evidence_deficiencies: tuple[str, ...]
    failed_research_refs: tuple[str, ...]
    inconclusive_research_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...]
    competing_explanations: tuple[str, ...]
    priority_score: float
    state: str
    human_review_required: bool
    preregistration_required: bool
    experiment_executed: bool
    scientific_finding_claimed: bool
    proof_validity: str
    hypothesis_sha256: str

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "hypothesis_sha256"}

    def validate(self) -> "CandidateHypothesis":
        _slug(self.hypothesis_id, "hypothesis_id")
        _slug(self.opportunity_id, "opportunity_id")
        if not self.domain_ids or any(x not in SCIENCE_DOMAINS for x in self.domain_ids):
            raise ValueError("hypothesis must reference registered science domains")
        if not self.gap_ids:
            raise ValueError("at least one source gap is required")
        for field in ("hypothesis_statement", "proposed_mechanism", "proposed_experiment"):
            _text(getattr(self, field), field)
        if not self.assumptions or not self.predicted_observations or not self.rejection_conditions:
            raise ValueError("hypothesis requires assumptions, predictions, and rejection conditions")
        if not self.competing_explanations:
            raise ValueError("competing explanations must be preserved")
        if self.state not in HYPOTHESIS_STATES:
            raise ValueError("unsupported hypothesis state")
        if (self.human_review_required, self.preregistration_required,
            self.experiment_executed, self.scientific_finding_claimed, self.proof_validity) != (
                True, True, False, False, "NOT_VERIFIED"):
            raise ValueError("candidate state cannot bypass review, preregistration, or proof controls")
        if not 0 <= self.priority_score <= 100:
            raise ValueError("priority score must be within [0, 100]")
        if self.hypothesis_sha256 != _digest(self.payload()):
            raise ValueError("hypothesis digest mismatch")
        return self


def register_opportunity(
    *, opportunity_id: str, gaps: Iterable[ScientificGap],
    connections: Iterable[CrossDisciplinaryConnection] = (),
    proposed_mechanism: str, assumptions: Iterable[str],
    predicted_observations: Iterable[str], rejection_conditions: Iterable[str],
    proposed_experiment: str, evidence_deficiencies: Iterable[str] = (),
    failed_research_refs: Iterable[str] = (), inconclusive_research_refs: Iterable[str] = (),
    counterexample_refs: Iterable[str] = (), competing_explanations: Iterable[str],
    scores: Mapping[str, int],
) -> ResearchOpportunity:
    """Create a digest-bound opportunity from supplied evidence and research records."""
    gap_items = tuple(g.validate() for g in gaps)
    connection_items = tuple(c.validate() for c in connections)
    gap_map = {g.gap_id: g for g in gap_items}
    connection_map = {c.connection_id: c for c in connection_items}
    if len(gap_map) != len(gap_items) or len(connection_map) != len(connection_items):
        raise ValueError("source identifiers must be unique")
    gap_ids = _ids(gap_map, "gap_ids")
    connection_ids = _ids(connection_map, "connection_ids", allow_empty=True)
    domains = {gap_map[x].domain_id for x in gap_ids}
    if len(domains) > 1 and not connection_ids:
        raise ValueError("cross-domain opportunities require at least one registered connection")
    if any(not ({c.left_gap_id, c.right_gap_id} <= set(gap_ids))
           for c in connection_items):
        raise ValueError("connection endpoints must be included among source gaps")
    if set(scores) != set(SCORE_FIELDS):
        raise ValueError("scores must contain exactly the six registered dimensions")
    score_values = {key: scores[key] for key in SCORE_FIELDS}
    for key in SCORE_FIELDS:
        _score(score_values[key], key)
    fields = dict(
        opportunity_id=opportunity_id, gap_ids=gap_ids, connection_ids=connection_ids,
        proposed_mechanism=_text(proposed_mechanism, "proposed_mechanism"),
        assumptions=tuple(assumptions), predicted_observations=tuple(predicted_observations),
        rejection_conditions=tuple(rejection_conditions),
        proposed_experiment=_text(proposed_experiment, "proposed_experiment"),
        evidence_deficiencies=tuple(evidence_deficiencies),
        failed_research_refs=tuple(failed_research_refs),
        inconclusive_research_refs=tuple(inconclusive_research_refs),
        counterexample_refs=tuple(counterexample_refs),
        competing_explanations=tuple(competing_explanations),
        **score_values,
    )
    result = ResearchOpportunity(**fields, opportunity_sha256=_digest(fields))
    return result.validate(gap_map, connection_map)


def generate_hypothesis(
    opportunity: ResearchOpportunity, *, gaps: Iterable[ScientificGap],
    connections: Iterable[CrossDisciplinaryConnection] = (),
    hypothesis_id: str,
) -> CandidateHypothesis:
    """Synthesize one candidate record; no external or implicit scientific inference occurs."""
    gap_items = tuple(g.validate() for g in gaps)
    connection_items = tuple(c.validate() for c in connections)
    gap_map = {g.gap_id: g for g in gap_items}
    connection_map = {c.connection_id: c for c in connection_items}
    opportunity.validate(gap_map, connection_map)
    domain_ids = tuple(sorted({gap_map[x].domain_id for x in opportunity.gap_ids}))
    discipline_ids = tuple(sorted({gap_map[x].discipline_id for x in opportunity.gap_ids}))
    score = calculate_hypothesis_priority({k: getattr(opportunity, k) for k in SCORE_FIELDS})
    statement = (
        f"If {opportunity.proposed_mechanism} operates under the stated assumptions, "
        f"then { ' and '.join(opportunity.predicted_observations) }."
    )
    fields = dict(
        hypothesis_id=hypothesis_id, opportunity_id=opportunity.opportunity_id,
        domain_ids=domain_ids, discipline_ids=discipline_ids,
        gap_ids=opportunity.gap_ids, connection_ids=opportunity.connection_ids,
        hypothesis_statement=statement, proposed_mechanism=opportunity.proposed_mechanism,
        assumptions=opportunity.assumptions,
        predicted_observations=opportunity.predicted_observations,
        rejection_conditions=opportunity.rejection_conditions,
        proposed_experiment=opportunity.proposed_experiment,
        evidence_deficiencies=opportunity.evidence_deficiencies,
        failed_research_refs=opportunity.failed_research_refs,
        inconclusive_research_refs=opportunity.inconclusive_research_refs,
        counterexample_refs=opportunity.counterexample_refs,
        competing_explanations=opportunity.competing_explanations,
        priority_score=score, state="CANDIDATE", human_review_required=True,
        preregistration_required=True, experiment_executed=False,
        scientific_finding_claimed=False, proof_validity="NOT_VERIFIED",
    )
    hypothesis = CandidateHypothesis(**fields, hypothesis_sha256=_digest(fields))
    return hypothesis.validate()


def rank_hypotheses(hypotheses: Iterable[CandidateHypothesis]) -> dict:
    """Rank candidates for human review; scores do not indicate correctness."""
    items = tuple(h.validate() for h in hypotheses)
    ids = [h.hypothesis_id for h in items]
    if len(ids) != len(set(ids)):
        raise ValueError("hypothesis identifiers must be unique")
    ranked = sorted(items, key=lambda h: (-h.priority_score, h.hypothesis_id))
    report = {
        "ranking_model": "weighted_hypothesis_review_priority_v1",
        "score_interpretation": "review priority only; not probability, truth, novelty, or proof",
        "hypothesis_count": len(ranked),
        "ranking": [{
            "rank": i, "hypothesis_id": h.hypothesis_id,
            "opportunity_id": h.opportunity_id, "domain_ids": list(h.domain_ids),
            "gap_ids": list(h.gap_ids), "connection_ids": list(h.connection_ids),
            "priority_score": h.priority_score, "state": h.state,
            "human_review_required": h.human_review_required,
            "preregistration_required": h.preregistration_required,
            "hypothesis_sha256": h.hypothesis_sha256,
        } for i, h in enumerate(ranked, 1)],
        "research_executed": False, "experiments_executed": False,
        "scientific_discoveries_claimed": False, "proof_validity": "NOT_VERIFIED",
    }
    report["report_sha256"] = _digest(report)
    return report


def validate_hypothesis_report(report: dict) -> bool:
    if report.get("ranking_model") != "weighted_hypothesis_review_priority_v1":
        raise ValueError("unknown hypothesis ranking model")
    rows = report.get("ranking")
    if not isinstance(rows, list) or report.get("hypothesis_count") != len(rows):
        raise ValueError("hypothesis count mismatch")
    if report.get("research_executed") is not False or report.get("experiments_executed") is not False:
        raise ValueError("candidate report cannot claim research execution")
    if report.get("scientific_discoveries_claimed") is not False:
        raise ValueError("candidate report cannot claim scientific discoveries")
    if report.get("proof_validity") != "NOT_VERIFIED":
        raise ValueError("proof validity must remain NOT_VERIFIED")
    ids = [x["hypothesis_id"] for x in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate hypothesis identifier")
    digest = report.get("report_sha256")
    payload = {k: v for k, v in report.items() if k != "report_sha256"}
    if digest != _digest(payload):
        raise ValueError("hypothesis report digest mismatch")
    return True
