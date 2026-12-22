"""Milestone 226: iterative independent re-challenge and workflow convergence tracking.

Convergence means a human-governed research workflow has stabilized or stopped.
It is never a mathematical proof or theorem-resolution signal.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from imia.hypothesis_refinement_225 import (
    HypothesisRefinementPortfolio, validate_hypothesis_refinement_portfolio,
)

OUTCOMES = frozenset({"SURVIVES_CHALLENGE", "COUNTEREXAMPLE_FOUND",
                      "ASSUMPTION_FAILURE", "INCONCLUSIVE", "BLOCKED"})
DECISIONS = frozenset({"CONTINUE", "STABILIZED_FOR_REVIEW", "WITHDRAW", "DEFER"})
TERMINAL = frozenset({"STABILIZED_FOR_REVIEW", "WITHDRAWN", "DEFERRED",
                      "NON_PROGRESS", "BUDGET_LIMIT"})
MAX_ITERATIONS = 12


def _jsonable(value):
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(x) for x in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


def _digest(value):
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _refs(value, name):
    if not isinstance(value, tuple) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise ValueError(f"{name} must be a tuple of non-empty strings")


@dataclass(frozen=True)
class RechallengeSubmission:
    hypothesis_id: str
    lineage_id: str
    iteration: int
    parent_cycle_sha256: str
    prior_revision_sha256: str
    revised_statement: str
    revised_scope: str
    revised_assumptions: tuple[str, ...]
    challenge_outcome: str
    challenge_protocol_ref: str
    independent_reviewer_ref: str
    independence_attestation_ref: str
    evidence_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...]
    assumption_failure_refs: tuple[str, ...]
    unresolved_gap_refs: tuple[str, ...]
    human_decision: str
    human_rationale: str
    recorded_at: str

    def validate(self):
        for name in ("hypothesis_id", "lineage_id", "parent_cycle_sha256",
                     "prior_revision_sha256", "revised_statement", "revised_scope",
                     "challenge_protocol_ref", "independent_reviewer_ref",
                     "independence_attestation_ref", "human_rationale", "recorded_at"):
            _required(getattr(self, name), name)
        for name in ("evidence_refs", "counterexample_refs", "assumption_failure_refs",
                     "unresolved_gap_refs", "revised_assumptions"):
            _refs(getattr(self, name), name)
        if not isinstance(self.iteration, int) or isinstance(self.iteration, bool) or self.iteration < 1:
            raise ValueError("iteration must be a positive integer")
        if len(self.parent_cycle_sha256) != 64 or len(self.prior_revision_sha256) != 64:
            raise ValueError("parent and prior revision digests must be SHA-256 hex strings")
        for digest in (self.parent_cycle_sha256, self.prior_revision_sha256):
            if any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("digests must be lowercase SHA-256 hex")
        if self.challenge_outcome not in OUTCOMES:
            raise ValueError("unsupported challenge outcome")
        if self.human_decision not in DECISIONS:
            raise ValueError("unsupported human decision")
        if not self.evidence_refs:
            raise ValueError("re-challenge requires evidence references")
        if not self.counterexample_refs and self.challenge_outcome == "COUNTEREXAMPLE_FOUND":
            raise ValueError("counterexample outcome requires counterexample references")
        if not self.assumption_failure_refs and self.challenge_outcome == "ASSUMPTION_FAILURE":
            raise ValueError("assumption failure requires failure references")
        if self.human_decision == "STABILIZED_FOR_REVIEW" and self.challenge_outcome != "SURVIVES_CHALLENGE":
            raise ValueError("stabilization for review requires a surviving fresh challenge")
        if self.challenge_outcome == "BLOCKED" and self.human_decision == "STABILIZED_FOR_REVIEW":
            raise ValueError("blocked challenge cannot be stabilized")
        return self


@dataclass(frozen=True)
class RechallengeAssessment:
    hypothesis_id: str
    lineage_id: str
    iteration: int
    revision_sha256: str
    challenge_outcome: str
    human_decision: str
    status: str
    repeated_counterexample_refs: tuple[str, ...]
    unresolved_gap_refs: tuple[str, ...]
    non_progress_reasons: tuple[str, ...]
    interpretation: str


@dataclass(frozen=True)
class RechallengeConvergencePortfolio:
    source_refinement_sha256: str
    assessments: tuple[RechallengeAssessment, ...]
    missing_rechallenge_ids: tuple[str, ...]
    active_lineage_ids: tuple[str, ...]
    stabilized_for_review_ids: tuple[str, ...]
    withdrawn_ids: tuple[str, ...]
    deferred_ids: tuple[str, ...]
    non_progress_ids: tuple[str, ...]
    budget_limited_ids: tuple[str, ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str


def build_rechallenge_convergence_portfolio(
    refinement: HypothesisRefinementPortfolio,
    submissions: Iterable[RechallengeSubmission],
    max_iterations: int = MAX_ITERATIONS,
) -> RechallengeConvergencePortfolio:
    validate_hypothesis_refinement_portfolio(refinement)
    if not isinstance(max_iterations, int) or isinstance(max_iterations, bool) or max_iterations < 1:
        raise ValueError("max_iterations must be a positive integer")
    if max_iterations > MAX_ITERATIONS:
        raise ValueError(f"max_iterations cannot exceed {MAX_ITERATIONS}")
    eligible = {a.hypothesis_id for a in refinement.assessments
                if a.status == "REVISED_PENDING_RECHALLENGE"}
    rows = tuple(submissions)
    seen = set()
    by_lineage = {}
    assessments = []
    for row in rows:
        row.validate()
        key = (row.lineage_id, row.iteration)
        if key in seen:
            raise ValueError("duplicate lineage iteration")
        seen.add(key)
        if row.hypothesis_id not in eligible:
            raise ValueError("only revised hypotheses pending re-challenge are eligible")
        if row.iteration > max_iterations:
            raise ValueError("iteration exceeds configured budget")
        by_lineage.setdefault(row.lineage_id, []).append(row)
    for lineage, sequence in by_lineage.items():
        sequence.sort(key=lambda x: x.iteration)
        prior_cycle = None
        prior_revision = None
        seen_revisions = set()
        seen_counterexamples = set()
        prior_assumptions = None
        prior_scope = None
        for row in sequence:
            if prior_cycle is not None and row.parent_cycle_sha256 != prior_cycle:
                raise ValueError("lineage parent-cycle digest does not match preceding cycle")
            if prior_revision is not None and row.prior_revision_sha256 != prior_revision:
                raise ValueError("prior revision digest does not match preceding revision")
            revision_payload = (row.hypothesis_id, row.revised_statement, row.revised_scope,
                                row.revised_assumptions)
            revision_digest = _digest(revision_payload)
            repeated_revision = revision_digest in seen_revisions
            repeated_counterexamples = tuple(sorted(set(row.counterexample_refs) & seen_counterexamples))
            reasons = []
            if repeated_revision:
                reasons.append("REVISION_DIGEST_REPEATED")
            if repeated_counterexamples:
                reasons.append("COUNTEREXAMPLE_REPEATED")
            if prior_assumptions is not None and row.revised_assumptions == prior_assumptions and row.revised_scope == prior_scope and row.challenge_outcome in {"COUNTEREXAMPLE_FOUND", "ASSUMPTION_FAILURE"}:
                reasons.append("SCOPE_AND_ASSUMPTIONS_UNCHANGED_AFTER_ADVERSE_RESULT")
            status = "ACTIVE"
            if reasons and row.human_decision == "CONTINUE":
                status = "NON_PROGRESS"
            elif row.human_decision == "STABILIZED_FOR_REVIEW":
                status = "STABILIZED_FOR_REVIEW"
            elif row.human_decision == "WITHDRAW":
                status = "WITHDRAWN"
            elif row.human_decision == "DEFER":
                status = "DEFERRED"
            elif row.iteration >= max_iterations and status == "ACTIVE":
                status = "BUDGET_LIMIT"
            if status == "ACTIVE" and row.challenge_outcome in {"COUNTEREXAMPLE_FOUND", "ASSUMPTION_FAILURE", "INCONCLUSIVE", "BLOCKED"}:
                status = "RECHALLENGE_REQUIRED"
            interpretation = {
                "ACTIVE": "Fresh challenge recorded; human-governed cycle remains active.",
                "RECHALLENGE_REQUIRED": "Adverse or inconclusive result requires another refinement and independent challenge.",
                "STABILIZED_FOR_REVIEW": "Human declared workflow stabilization after a surviving challenge; this is not proof.",
                "WITHDRAWN": "Researcher withdrew this lineage; its history remains preserved.",
                "DEFERRED": "Researcher deferred this lineage.",
                "NON_PROGRESS": "Repeated revision or unresolved failure pattern detected; human intervention required.",
                "BUDGET_LIMIT": "Iteration budget reached; no claim of convergence or proof is made.",
            }[status]
            assessments.append(RechallengeAssessment(
                row.hypothesis_id, lineage, row.iteration, revision_digest,
                row.challenge_outcome, row.human_decision, status,
                repeated_counterexamples, row.unresolved_gap_refs, tuple(reasons), interpretation))
            prior_cycle = _digest((row, status, revision_digest))
            prior_revision = revision_digest
            seen_revisions.add(revision_digest)
            seen_counterexamples.update(row.counterexample_refs)
            prior_assumptions, prior_scope = row.revised_assumptions, row.revised_scope
    supplied = {a.hypothesis_id for a in assessments}
    fields = dict(
        source_refinement_sha256=refinement.portfolio_sha256,
        assessments=tuple(assessments),
        missing_rechallenge_ids=tuple(sorted(eligible - supplied)),
        active_lineage_ids=tuple(sorted({a.lineage_id for a in assessments if a.status in {"ACTIVE", "RECHALLENGE_REQUIRED"}})),
        stabilized_for_review_ids=tuple(sorted({a.hypothesis_id for a in assessments if a.status == "STABILIZED_FOR_REVIEW"})),
        withdrawn_ids=tuple(sorted({a.hypothesis_id for a in assessments if a.status == "WITHDRAWN"})),
        deferred_ids=tuple(sorted({a.hypothesis_id for a in assessments if a.status == "DEFERRED"})),
        non_progress_ids=tuple(sorted({a.hypothesis_id for a in assessments if a.status == "NON_PROGRESS"})),
        budget_limited_ids=tuple(sorted({a.hypothesis_id for a in assessments if a.status == "BUDGET_LIMIT"})),
        proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED", claim_state_mutated=False,
    )
    return RechallengeConvergencePortfolio(**fields, portfolio_sha256=_digest(fields))


def validate_rechallenge_convergence_portfolio(portfolio: RechallengeConvergencePortfolio) -> bool:
    if not isinstance(portfolio, RechallengeConvergencePortfolio):
        raise ValueError("RechallengeConvergencePortfolio required")
    if (portfolio.proof_validity, portfolio.theorem_resolution, portfolio.claim_state_mutated) != ("NOT_VERIFIED", "NOT_ASSESSED", False):
        raise ValueError("workflow convergence cannot promote theorem or proof state")
    if len({(a.lineage_id, a.iteration) for a in portfolio.assessments}) != len(portfolio.assessments):
        raise ValueError("duplicate lineage iteration")
    payload = {k: v for k, v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(payload) != portfolio.portfolio_sha256:
        raise ValueError("convergence portfolio digest mismatch")
    return True
