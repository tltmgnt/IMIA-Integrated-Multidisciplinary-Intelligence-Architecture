"""Milestone 215: six-problem evidence coverage and adjudication dashboard.

The dashboard aggregates explicitly supplied dossier snapshots. Missing inputs remain
unknown/incomplete; this module never fabricates evidence or promotes proof validity.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

MILLENNIUM_PROBLEMS = (
    "riemann_hypothesis",
    "p_vs_np",
    "navier_stokes",
    "yang_mills",
    "birch_swinnerton_dyer",
    "hodge_conjecture",
)
REQUIRED_EVIDENCE = (
    "problem_statement",
    "formal_statement",
    "candidate_artifact",
    "execution_receipt",
    "runner_attestation",
    "independent_reproduction",
    "adjudication_report",
)
REPRODUCTION_STATES = frozenset({
    "NOT_STARTED", "IN_PROGRESS", "REPRODUCED", "FAILED", "INCONCLUSIVE"
})
ADJUDICATION_STATES = frozenset({
    "NOT_REQUIRED", "AWAITING_REVIEW", "DISPUTED", "INCONCLUSIVE",
    "CONSENSUS_UPHELD", "CONSENSUS_DISMISSED",
})
PROOF_VALIDITY = "NOT_VERIFIED"
THEOREM_RESOLUTION = "NOT_ASSESSED"


def _nonempty(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class DossierSnapshot:
    problem_id: str
    evidence_refs: tuple[tuple[str, str], ...]
    blockers: tuple[str, ...] = ()
    reproduction_state: str = "NOT_STARTED"
    adjudication_state: str = "AWAITING_REVIEW"
    accepted_reviewer_count: int = 0
    independent_organization_count: int = 0
    source_revision: str = ""

    def validate(self) -> "DossierSnapshot":
        _nonempty(self.problem_id, "problem_id")
        if self.problem_id not in MILLENNIUM_PROBLEMS:
            raise ValueError("unsupported Millennium problem_id")
        if not isinstance(self.evidence_refs, tuple):
            raise ValueError("evidence_refs must be a tuple of (evidence_type, reference)")
        names = []
        for item in self.evidence_refs:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("each evidence reference must be a two-item tuple")
            name, ref = item
            _nonempty(name, "evidence_type")
            _nonempty(ref, "evidence reference")
            if name not in REQUIRED_EVIDENCE:
                raise ValueError(f"unsupported evidence type: {name}")
            names.append(name)
        if len(names) != len(set(names)):
            raise ValueError("duplicate evidence type")
        if not isinstance(self.blockers, tuple) or any(
                not isinstance(x, str) or not x.strip() for x in self.blockers):
            raise ValueError("blockers must be a tuple of non-empty strings")
        if self.reproduction_state not in REPRODUCTION_STATES:
            raise ValueError("unsupported reproduction_state")
        if self.adjudication_state not in ADJUDICATION_STATES:
            raise ValueError("unsupported adjudication_state")
        for name, value in (("accepted_reviewer_count", self.accepted_reviewer_count),
                            ("independent_organization_count", self.independent_organization_count)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.independent_organization_count > self.accepted_reviewer_count:
            raise ValueError("independent organization count cannot exceed accepted reviewers")
        if self.adjudication_state.startswith("CONSENSUS_") and (
                self.accepted_reviewer_count < 2 or self.independent_organization_count < 2):
            raise ValueError("consensus requires at least two accepted reviewers across two organizations")
        _nonempty(self.source_revision, "source_revision")
        return self


@dataclass(frozen=True)
class DossierStatus:
    problem_id: str
    supplied_evidence: tuple[str, ...]
    missing_evidence: tuple[str, ...]
    evidence_coverage: float
    blockers: tuple[str, ...]
    reproduction_state: str
    adjudication_state: str
    accepted_reviewer_count: int
    independent_organization_count: int
    review_ready: bool
    source_revision: str


@dataclass(frozen=True)
class PortfolioDashboard:
    expected_problem_ids: tuple[str, ...]
    dossier_statuses: tuple[DossierStatus, ...]
    missing_dossiers: tuple[str, ...]
    evidence_items_expected: int
    evidence_items_supplied: int
    portfolio_evidence_coverage: float
    reproduction_counts: tuple[tuple[str, int], ...]
    adjudication_counts: tuple[tuple[str, int], ...]
    review_ready_count: int
    blocker_count: int
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    dashboard_sha256: str


def build_portfolio_dashboard(
    dossiers: Iterable[DossierSnapshot],
    *,
    expected_problem_ids: tuple[str, ...] = MILLENNIUM_PROBLEMS,
) -> PortfolioDashboard:
    """Build a deterministic dashboard from real, caller-supplied dossier snapshots."""
    if not isinstance(expected_problem_ids, tuple) or not expected_problem_ids:
        raise ValueError("expected_problem_ids must be a non-empty tuple")
    if len(expected_problem_ids) != len(set(expected_problem_ids)) or any(
            p not in MILLENNIUM_PROBLEMS for p in expected_problem_ids):
        raise ValueError("expected_problem_ids must contain unique supported problem IDs")
    by_problem = {}
    for dossier in dossiers:
        dossier.validate()
        if dossier.problem_id not in expected_problem_ids:
            raise ValueError("dossier is outside expected_problem_ids")
        if dossier.problem_id in by_problem:
            raise ValueError("duplicate dossier for problem")
        by_problem[dossier.problem_id] = dossier

    statuses = []
    for problem_id in expected_problem_ids:
        dossier = by_problem.get(problem_id)
        if dossier is None:
            continue
        supplied = tuple(sorted(name for name, _ in dossier.evidence_refs))
        missing = tuple(name for name in REQUIRED_EVIDENCE if name not in supplied)
        coverage = len(supplied) / len(REQUIRED_EVIDENCE)
        blockers = list(dossier.blockers)
        blockers.extend(f"MISSING_EVIDENCE:{name}" for name in missing)
        if dossier.reproduction_state != "REPRODUCED":
            blockers.append(f"REPRODUCTION:{dossier.reproduction_state}")
        if dossier.adjudication_state in {"AWAITING_REVIEW", "DISPUTED", "INCONCLUSIVE"}:
            blockers.append(f"ADJUDICATION:{dossier.adjudication_state}")
        ready = not blockers and dossier.adjudication_state in {
            "NOT_REQUIRED", "CONSENSUS_UPHELD", "CONSENSUS_DISMISSED"
        }
        statuses.append(DossierStatus(
            problem_id, supplied, missing, coverage, tuple(dict.fromkeys(blockers)),
            dossier.reproduction_state, dossier.adjudication_state,
            dossier.accepted_reviewer_count, dossier.independent_organization_count,
            ready, dossier.source_revision,
        ))

    supplied_total = sum(len(s.supplied_evidence) for s in statuses)
    expected_total = len(expected_problem_ids) * len(REQUIRED_EVIDENCE)
    reproduction_counts = tuple((state, sum(
        s.reproduction_state == state for s in statuses)) for state in sorted(REPRODUCTION_STATES))
    adjudication_counts = tuple((state, sum(
        s.adjudication_state == state for s in statuses)) for state in sorted(ADJUDICATION_STATES))
    fields = dict(
        expected_problem_ids=expected_problem_ids,
        dossier_statuses=tuple(statuses),
        missing_dossiers=tuple(p for p in expected_problem_ids if p not in by_problem),
        evidence_items_expected=expected_total,
        evidence_items_supplied=supplied_total,
        portfolio_evidence_coverage=(supplied_total / expected_total if expected_total else 0.0),
        reproduction_counts=reproduction_counts,
        adjudication_counts=adjudication_counts,
        review_ready_count=sum(s.review_ready for s in statuses),
        blocker_count=sum(len(s.blockers) for s in statuses),
        proof_validity=PROOF_VALIDITY,
        theorem_resolution=THEOREM_RESOLUTION,
        claim_state_mutated=False,
    )
    return PortfolioDashboard(**fields, dashboard_sha256=_digest(fields))


def validate_dashboard(dashboard: PortfolioDashboard) -> bool:
    if not isinstance(dashboard, PortfolioDashboard):
        raise ValueError("PortfolioDashboard required")
    fields = {k: v for k, v in asdict(dashboard).items() if k != "dashboard_sha256"}
    if _digest(fields) != dashboard.dashboard_sha256:
        raise ValueError("dashboard digest mismatch")
    if (dashboard.proof_validity, dashboard.theorem_resolution,
            dashboard.claim_state_mutated) != (PROOF_VALIDITY, THEOREM_RESOLUTION, False):
        raise ValueError("dashboard cannot promote proof or theorem state")
    return True
