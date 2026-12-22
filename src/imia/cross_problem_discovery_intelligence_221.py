"""Milestone 221: creative human-temporal-topological cross-problem discovery.

This deterministic engine turns validated transfer findings, experiment outcomes,
counterexamples, and explicit evidence gaps into reviewable research hypotheses.
It does not prove, execute, authenticate, or automatically accept hypotheses.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from imia.six_problem_evidence_dashboard_215 import MILLENNIUM_PROBLEMS
from imia.cross_problem_knowledge_transfer_219 import (
    KnowledgeTransfer, TransferLedger, validate_transfer_ledger,
)
from imia.cross_problem_transfer_validation_220 import (
    TransferValidationPortfolio, TransferExperimentRecord,
    validate_validation_portfolio,
)

HYPOTHESIS_STATES = frozenset({
    "PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REFUTED",
    "INCONCLUSIVE", "BLOCKED",
})
OUTCOME_TEMPLATES = {
    "IMPROVED": ("EXTENSION", "Test whether the observed method improvement generalizes under the target problem's stated assumptions."),
    "NO_IMPROVEMENT": ("BOUNDARY_CONDITION", "Identify the structural or parameter boundary that explains the absence of measurable improvement."),
    "REGRESSED": ("INCOMPATIBILITY", "Test which target-specific structural feature makes the transferred method regress."),
    "COUNTEREXAMPLE_FOUND": ("INVARIANT_REFINEMENT", "Refine the proposed invariant or conjectural scope to account for the recorded counterexample."),
    "INCONCLUSIVE": ("MEASUREMENT_DESIGN", "Design a discriminating experiment that resolves the current measurement or evidence ambiguity."),
}


def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _jsonable(value: object) -> object:
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(x) for x in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


def _digest(value: object) -> str:
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class EvidenceGap:
    gap_id: str
    problem_id: str
    description: str
    missing_evidence_types: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()

    def validate(self) -> "EvidenceGap":
        for name in ("gap_id", "problem_id", "description"):
            _nonempty(getattr(self, name), name)
        if self.problem_id not in MILLENNIUM_PROBLEMS:
            raise ValueError("unsupported gap problem_id")
        if not isinstance(self.missing_evidence_types, tuple) or not self.missing_evidence_types or any(
            not isinstance(x, str) or not x.strip() for x in self.missing_evidence_types
        ):
            raise ValueError("missing_evidence_types must be a non-empty tuple")
        if len(set(self.missing_evidence_types)) != len(self.missing_evidence_types):
            raise ValueError("duplicate missing evidence type")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(x, str) or not x.strip() for x in self.evidence_refs
        ):
            raise ValueError("evidence_refs must be a tuple of non-empty strings")
        return self


@dataclass(frozen=True)
class ResearchHypothesis:
    hypothesis_id: str
    target_problem_id: str
    origin_kind: str
    transfer_id: str
    experiment_id: str
    gap_id: str
    hypothesis_type: str
    statement: str
    rationale: str
    assumptions: tuple[str, ...]
    supporting_evidence_refs: tuple[str, ...]
    contradicting_evidence_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...]
    temporal_phase: str
    topological_relation: str
    next_experiment_proposal: str
    confidence_heuristic: int
    confidence_semantics: str
    state: str = "PROPOSED"
    review_evidence_ref: str = ""
    human_review_required: bool = True

    def validate(self) -> "ResearchHypothesis":
        for field in ("hypothesis_id", "target_problem_id", "origin_kind",
                      "hypothesis_type", "statement", "rationale",
                      "temporal_phase", "topological_relation",
                      "next_experiment_proposal", "confidence_semantics"):
            _nonempty(getattr(self, field), field)
        if self.target_problem_id not in MILLENNIUM_PROBLEMS:
            raise ValueError("unsupported target_problem_id")
        if self.origin_kind not in {"EXPERIMENT_FINDING", "EVIDENCE_GAP"}:
            raise ValueError("unsupported origin_kind")
        for field in ("transfer_id", "experiment_id", "gap_id", "review_evidence_ref"):
            if not isinstance(getattr(self, field), str):
                raise ValueError(f"{field} must be a string")
        for field in ("assumptions", "supporting_evidence_refs",
                      "contradicting_evidence_refs", "counterexample_refs"):
            value = getattr(self, field)
            if not isinstance(value, tuple) or any(not isinstance(x, str) or not x.strip() for x in value):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
        if isinstance(self.confidence_heuristic, bool) or not isinstance(self.confidence_heuristic, int) or not 0 <= self.confidence_heuristic <= 5:
            raise ValueError("confidence_heuristic must be an ordinal integer in [0, 5]")
        if self.confidence_semantics != "heuristic prioritization only; not probability":
            raise ValueError("confidence semantics must explicitly disclaim probability")
        if self.state not in HYPOTHESIS_STATES:
            raise ValueError("unsupported hypothesis state")
        if not isinstance(self.human_review_required, bool) or not self.human_review_required:
            raise ValueError("human review is mandatory")
        if self.state != "PROPOSED" and not self.review_evidence_ref.strip():
            raise ValueError("state advancement requires review_evidence_ref")
        if self.origin_kind == "EXPERIMENT_FINDING" and (not self.transfer_id or not self.experiment_id):
            raise ValueError("experiment hypothesis requires transfer and experiment IDs")
        if self.origin_kind == "EVIDENCE_GAP" and not self.gap_id:
            raise ValueError("gap hypothesis requires gap_id")
        if self.counterexample_refs and not self.contradicting_evidence_refs:
            raise ValueError("counterexamples must also be retained as contradicting evidence")
        return self


@dataclass(frozen=True)
class DiscoveryPortfolio:
    hypotheses: tuple[ResearchHypothesis, ...]
    state_counts: tuple[tuple[str, int], ...]
    problem_counts: tuple[tuple[str, int], ...]
    origin_counts: tuple[tuple[str, int], ...]
    covered_problem_ids: tuple[str, ...]
    uncovered_problem_ids: tuple[str, ...]
    evidence_gap_count: int
    counterexample_link_count: int
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str


def advance_hypothesis(hypothesis: ResearchHypothesis, next_state: str,
                       review_evidence_ref: str) -> ResearchHypothesis:
    hypothesis.validate()
    _nonempty(review_evidence_ref, "review_evidence_ref")
    sequence = ("PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REFUTED", "INCONCLUSIVE", "BLOCKED")
    if hypothesis.state != "PROPOSED" and hypothesis.state in {"SUPPORTED", "REFUTED", "INCONCLUSIVE", "BLOCKED"}:
        raise ValueError("terminal hypothesis state cannot be advanced")
    if next_state not in sequence or sequence.index(next_state) != sequence.index(hypothesis.state) + 1:
        raise ValueError("only the next sequential hypothesis state is permitted")
    from dataclasses import replace
    return replace(hypothesis, state=next_state,
                   review_evidence_ref=review_evidence_ref).validate()


def generate_hypotheses(ledger: TransferLedger,
                       validation: TransferValidationPortfolio,
                       gaps: Iterable[EvidenceGap] = (),
                       *, expected_problem_ids: tuple[str, ...] = MILLENNIUM_PROBLEMS
                       ) -> DiscoveryPortfolio:
    validate_transfer_ledger(ledger)
    transfer_rows = ledger.transfers
    validate_validation_portfolio(validation, transfer_rows)
    if not isinstance(expected_problem_ids, tuple) or not expected_problem_ids or len(set(expected_problem_ids)) != len(expected_problem_ids):
        raise ValueError("expected_problem_ids must be a unique non-empty tuple")
    if any(p not in MILLENNIUM_PROBLEMS for p in expected_problem_ids):
        raise ValueError("unsupported expected problem ID")
    transfers = {t.transfer_id: t for t in transfer_rows}
    experiments = validation.records
    rows: list[ResearchHypothesis] = []
    for record in experiments:
        plan = record.plan
        transfer = transfers.get(plan.transfer_id)
        if transfer is None or transfer.state != "ACCEPTED_FOR_REUSE":
            raise ValueError("hypothesis generation requires accepted transfer")
        if plan.target_problem_id not in expected_problem_ids:
            raise ValueError("experiment target outside expected_problem_ids")
        if record.result is None:
            continue
        result = record.result
        kind, template = OUTCOME_TEMPLATES[result.outcome]
        counter = result.counterexample_refs
        support = (transfer.adjudication_ref, result.evidence_ref) + ((result.independent_reproduction_ref,) if result.independent_reproduction_ref else ())
        contradict = counter + ((result.evidence_ref,) if result.outcome in {"NO_IMPROVEMENT", "REGRESSED", "COUNTEREXAMPLE_FOUND", "INCONCLUSIVE"} else ())
        confidence = 4 if result.independent_reproduction_ref else (3 if result.outcome == "IMPROVED" else 2)
        statement = f"For {plan.target_problem_id}, test whether {template.lower()} Transfer {transfer.transfer_id} and experiment {plan.experiment_id} motivate this target-specific conjectural direction: {plan.hypothesis}"
        rows.append(ResearchHypothesis(
            hypothesis_id=f"H221-{plan.experiment_id}", target_problem_id=plan.target_problem_id,
            origin_kind="EXPERIMENT_FINDING", transfer_id=transfer.transfer_id,
            experiment_id=plan.experiment_id, gap_id="", hypothesis_type=kind,
            statement=statement, rationale=f"Reported outcome {result.outcome}; {template}",
            assumptions=transfer.applicability_assumptions + (plan.baseline_definition, plan.success_metric),
            supporting_evidence_refs=support, contradicting_evidence_refs=contradict,
            counterexample_refs=counter, temporal_phase=(
                "POST_REPRODUCTION" if result.independent_reproduction_ref else "POST_REPORTED_RESULT"),
            topological_relation=f"{transfer.source_problem_id} -> {transfer.target_problem_id}; {transfer.transfer_type}",
            next_experiment_proposal=f"Preregister a discriminating target-specific experiment using {plan.protocol_ref}; compare against: {plan.baseline_definition}.",
            confidence_heuristic=confidence,
            confidence_semantics="heuristic prioritization only; not probability",
        ).validate())
    gap_rows = tuple(gaps)
    seen_gaps = set()
    for gap in gap_rows:
        gap.validate()
        if gap.gap_id in seen_gaps:
            raise ValueError("duplicate gap_id")
        seen_gaps.add(gap.gap_id)
        if gap.problem_id not in expected_problem_ids:
            raise ValueError("gap problem outside expected_problem_ids")
        related = tuple(t for t in transfer_rows if t.target_problem_id == gap.problem_id and t.state == "ACCEPTED_FOR_REUSE")
        transfer = related[0] if related else None
        statement = (f"For {gap.problem_id}, investigate whether the missing evidence components "
                     f"{', '.join(gap.missing_evidence_types)} can be connected by a new structural lemma, "
                     f"invariant, or computationally testable intermediate claim.")
        rows.append(ResearchHypothesis(
            hypothesis_id=f"H221-GAP-{gap.gap_id}", target_problem_id=gap.problem_id,
            origin_kind="EVIDENCE_GAP", transfer_id=transfer.transfer_id if transfer else "",
            experiment_id="", gap_id=gap.gap_id, hypothesis_type="EVIDENCE_BRIDGE",
            statement=statement, rationale=f"Explicit unresolved evidence gap: {gap.description}",
            assumptions=("Gap description is a research prompt, not evidence of a mathematical implication.",),
            supporting_evidence_refs=gap.evidence_refs, contradicting_evidence_refs=(),
            counterexample_refs=(), temporal_phase="GAP_IDENTIFIED",
            topological_relation=("accepted-transfer-connected" if transfer else "unconnected-gap"),
            next_experiment_proposal="Define the missing object precisely, preregister a falsifiable intermediate claim, and specify a counterexample search.",
            confidence_heuristic=1,
            confidence_semantics="heuristic prioritization only; not probability",
        ).validate())
    ids = [h.hypothesis_id for h in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate hypothesis IDs")
    counts = tuple((s, sum(h.state == s for h in rows)) for s in sorted(HYPOTHESIS_STATES))
    problems = tuple((p, sum(h.target_problem_id == p for h in rows)) for p in expected_problem_ids)
    origins = tuple((o, sum(h.origin_kind == o for h in rows)) for o in ("EXPERIMENT_FINDING", "EVIDENCE_GAP"))
    covered = tuple(p for p, n in problems if n)
    fields = dict(hypotheses=tuple(rows), state_counts=counts, problem_counts=problems,
                  origin_counts=origins, covered_problem_ids=covered,
                  uncovered_problem_ids=tuple(p for p in expected_problem_ids if p not in covered),
                  evidence_gap_count=len(gap_rows),
                  counterexample_link_count=sum(len(h.counterexample_refs) for h in rows),
                  proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED",
                  claim_state_mutated=False)
    return DiscoveryPortfolio(**fields, portfolio_sha256=_digest(fields))


def validate_discovery_portfolio(portfolio: DiscoveryPortfolio) -> bool:
    if not isinstance(portfolio, DiscoveryPortfolio):
        raise ValueError("DiscoveryPortfolio required")
    ids = set()
    for hypothesis in portfolio.hypotheses:
        hypothesis.validate()
        if hypothesis.hypothesis_id in ids:
            raise ValueError("duplicate hypothesis ID")
        ids.add(hypothesis.hypothesis_id)
    fields = {k: v for k, v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(fields) != portfolio.portfolio_sha256:
        raise ValueError("discovery portfolio digest mismatch")
    if (portfolio.proof_validity, portfolio.theorem_resolution, portfolio.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("hypothesis generation cannot promote proof or theorem state")
    if any(h.state != "PROPOSED" for h in portfolio.hypotheses):
        raise ValueError("generated portfolio cannot auto-promote hypothesis state")
    return True
