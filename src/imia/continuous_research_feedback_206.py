"""Continuous research feedback and topological gap prioritization (Milestone 206).

This module ranks declared research gaps, proposes bounded next actions, and
records evidence feedback. It does not prove theorems or automatically close
mathematical obligations.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

_SHA = re.compile(r"^[0-9a-f]{64}$")
_GAP_TYPES = frozenset({
    "STATEMENT", "SEMANTIC_EQUIVALENCE", "PROOF_OBLIGATION", "DEPENDENCY",
    "ASSUMPTION", "COMPUTATION", "REPRODUCTION", "EVIDENCE", "ADVERSARIAL",
})
_EVIDENCE_STATES = frozenset({"PROPOSED", "COLLECTED", "INDEPENDENTLY_VERIFIED", "REJECTED", "INCONCLUSIVE"})
_GAP_STATES = frozenset({"OPEN", "IN_PROGRESS", "EVIDENCE_PENDING", "READY_FOR_REVIEW", "BLOCKED"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha(value, name):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _unit(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ValueError(name + " must be numeric in [0, 1]")
    return float(value)


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


@dataclass(frozen=True)
class ResearchGap:
    gap_id: str
    problem_id: str
    gap_type: str
    description: str
    obligation_id: str
    severity: float
    dependency_centrality: float
    uncertainty: float
    tractability: float
    evidence_deficit: float
    estimated_effort: float
    state: str = "OPEN"

    def validate(self):
        for name in ("gap_id", "description", "obligation_id"):
            _required(getattr(self, name), name)
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("gap must reference a canonical open problem")
        if self.gap_type not in _GAP_TYPES:
            raise ValueError("unsupported gap type")
        if self.state not in _GAP_STATES:
            raise ValueError("unsupported gap state")
        for name in ("severity", "dependency_centrality", "uncertainty",
                     "tractability", "evidence_deficit", "estimated_effort"):
            _unit(getattr(self, name), name)


@dataclass(frozen=True)
class ResearchEvidence:
    evidence_id: str
    gap_id: str
    problem_id: str
    artifact_sha256: str
    state: str
    method: str
    reviewer_id: str = ""
    organization_id: str = ""

    def validate(self):
        for name in ("evidence_id", "gap_id", "method"):
            _required(getattr(self, name), name)
        if self.problem_id not in OPEN_PROBLEM_IDS:
            raise ValueError("evidence references a non-open problem")
        _sha(self.artifact_sha256, "artifact_sha256")
        if self.state not in _EVIDENCE_STATES:
            raise ValueError("unsupported evidence state")
        if self.state == "INDEPENDENTLY_VERIFIED":
            _required(self.reviewer_id, "reviewer_id")
            _required(self.organization_id, "organization_id")


@dataclass(frozen=True)
class GapPriority:
    gap_id: str
    problem_id: str
    priority_score: float
    rank: int
    recommended_action: str
    rationale: tuple[str, ...]


@dataclass(frozen=True)
class GapFeedback:
    gap_id: str
    previous_state: str
    resulting_state: str
    evidence_ids: tuple[str, ...]
    evidence_digest: str
    closure_authorized: bool
    blockers: tuple[str, ...]


@dataclass(frozen=True)
class ResearchFeedbackReport:
    problem_id: str
    priorities: tuple[GapPriority, ...]
    feedback: tuple[GapFeedback, ...]
    open_gap_count: int
    review_ready_gap_count: int
    closed_gap_count: int
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _score(gap: ResearchGap) -> float:
    # Higher values mean greater urgency; effort dampens but never eliminates priority.
    benefit = (0.30 * gap.severity + 0.20 * gap.dependency_centrality
               + 0.20 * gap.uncertainty + 0.20 * gap.tractability
               + 0.10 * gap.evidence_deficit)
    return round(benefit / (0.25 + gap.estimated_effort), 8)


def _action(gap: ResearchGap) -> str:
    actions = {
        "STATEMENT": "Freeze the target statement and verify versioned formalization.",
        "SEMANTIC_EQUIVALENCE": "Obtain an independent human semantic-equivalence review.",
        "PROOF_OBLIGATION": "Decompose the obligation into explicit lemmas and dependencies.",
        "DEPENDENCY": "Audit imported lemmas, axioms, and dependency provenance.",
        "ASSUMPTION": "Enumerate assumptions and test whether each is justified by the target problem.",
        "COMPUTATION": "Design a bounded experiment with reproducible inputs and falsification criteria.",
        "REPRODUCTION": "Request an independent replay using a separately controlled environment.",
        "EVIDENCE": "Collect artifact-backed evidence and validate provenance and digests.",
        "ADVERSARIAL": "Commission an independent counterexample and adversarial challenge review.",
    }
    return actions[gap.gap_type]


def prioritize_research_gaps(gaps: Iterable[ResearchGap]) -> tuple[GapPriority, ...]:
    rows = tuple(gaps)
    seen = set()
    for gap in rows:
        if not isinstance(gap, ResearchGap):
            raise ValueError("ResearchGap records required")
        gap.validate()
        if gap.gap_id in seen:
            raise ValueError("duplicate gap ID")
        seen.add(gap.gap_id)
    ordered = sorted(rows, key=lambda g: (-_score(g), g.problem_id, g.gap_id))
    priorities = []
    for rank, gap in enumerate(ordered, 1):
        score = _score(gap)
        reasons = (
            f"severity={gap.severity:.3f}",
            f"dependency_centrality={gap.dependency_centrality:.3f}",
            f"uncertainty={gap.uncertainty:.3f}",
            f"tractability={gap.tractability:.3f}",
            f"evidence_deficit={gap.evidence_deficit:.3f}",
            f"estimated_effort={gap.estimated_effort:.3f}",
        )
        priorities.append(GapPriority(gap.gap_id, gap.problem_id, score, rank, _action(gap), reasons))
    return tuple(priorities)


def evaluate_gap_feedback(
    gaps: Iterable[ResearchGap],
    evidence: Iterable[ResearchEvidence],
    *,
    external_closure_authorizations: dict[str, str] | None = None,
    external_closure_authorization_verifier=None,
) -> tuple[GapFeedback, ...]:
    """Update workflow state from evidence; closure requires external authority."""
    gap_rows = tuple(gaps)
    evidence_rows = tuple(evidence)
    by_id = {}
    for gap in gap_rows:
        gap.validate()
        if gap.gap_id in by_id:
            raise ValueError("duplicate gap ID")
        by_id[gap.gap_id] = gap
    evidence_by_gap = {key: [] for key in by_id}
    evidence_ids = set()
    for item in evidence_rows:
        if not isinstance(item, ResearchEvidence):
            raise ValueError("ResearchEvidence records required")
        item.validate()
        if item.evidence_id in evidence_ids:
            raise ValueError("duplicate evidence ID")
        evidence_ids.add(item.evidence_id)
        if item.gap_id not in by_id:
            raise ValueError("evidence references unknown gap")
        gap = by_id[item.gap_id]
        if item.problem_id != gap.problem_id:
            raise ValueError("cross-problem evidence is not permitted")
        evidence_by_gap[item.gap_id].append(item)
    authorizations = external_closure_authorizations or {}
    if set(authorizations) - set(by_id):
        raise ValueError("closure authorization references unknown gap")
    result = []
    for gap_id, gap in by_id.items():
        items = evidence_by_gap[gap_id]
        blockers = []
        independently_verified = [x for x in items if x.state == "INDEPENDENTLY_VERIFIED"]
        rejected = [x for x in items if x.state == "REJECTED"]
        if gap.state == "CLOSED_BY_EXTERNAL_AUTHORITY":
            resulting = gap.state
        elif gap_id in authorizations:
            _sha(authorizations[gap_id], "external closure authorization digest")
            authorized = False
            if external_closure_authorization_verifier is not None:
                try:
                    authorized = bool(external_closure_authorization_verifier(
                        gap_id, authorizations[gap_id]))
                except Exception:
                    authorized = False
            if not authorized:
                blockers.append("EXTERNAL_CLOSURE_AUTHORIZATION_NOT_AUTHENTICATED")
                resulting = "BLOCKED"
            elif not independently_verified:
                blockers.append("EXTERNAL_CLOSURE_AUTHORIZATION_WITHOUT_VERIFIED_EVIDENCE")
                resulting = "BLOCKED"
            else:
                resulting = "CLOSED_BY_EXTERNAL_AUTHORITY"
        elif rejected:
            blockers.append("REJECTED_EVIDENCE_REQUIRES_RESEARCH_REVISION")
            resulting = "BLOCKED"
        elif independently_verified:
            resulting = "READY_FOR_REVIEW"
            blockers.append("EXTERNAL_REVIEW_REQUIRED_BEFORE_CLOSURE")
        elif items:
            resulting = "EVIDENCE_PENDING"
            blockers.append("INDEPENDENT_VERIFICATION_REQUIRED")
        else:
            resulting = "OPEN" if gap.state == "OPEN" else "IN_PROGRESS"
            blockers.append("NO_NEW_EVIDENCE")
        evidence_payload = [asdict(x) for x in sorted(items, key=lambda x: x.evidence_id)]
        result.append(GapFeedback(
            gap_id, gap.state, resulting,
            tuple(sorted(x.evidence_id for x in items)),
            _digest(evidence_payload), resulting == "CLOSED_BY_EXTERNAL_AUTHORITY",
            tuple(blockers)))
    return tuple(result)


def build_research_feedback_report(
    problem_id: str,
    gaps: Iterable[ResearchGap],
    evidence: Iterable[ResearchEvidence],
    *,
    external_closure_authorizations: dict[str, str] | None = None,
    external_closure_authorization_verifier=None,
) -> ResearchFeedbackReport:
    if problem_id not in OPEN_PROBLEM_IDS:
        raise ValueError("unknown or non-open problem")
    gap_rows = tuple(gaps)
    if any(x.problem_id != problem_id for x in gap_rows):
        raise ValueError("all gaps must belong to report problem")
    evidence_rows = tuple(evidence)
    priorities = prioritize_research_gaps(gap_rows)
    feedback = evaluate_gap_feedback(
        gap_rows, evidence_rows,
        external_closure_authorizations=external_closure_authorizations,
        external_closure_authorization_verifier=external_closure_authorization_verifier)
    open_count = sum(x.resulting_state in {"OPEN", "IN_PROGRESS", "EVIDENCE_PENDING", "BLOCKED"} for x in feedback)
    ready = sum(x.resulting_state == "READY_FOR_REVIEW" for x in feedback)
    closed = sum(x.resulting_state == "CLOSED_BY_EXTERNAL_AUTHORITY" for x in feedback)
    payload = {
        "problem_id": problem_id, "priorities": [asdict(x) for x in priorities],
        "feedback": [asdict(x) for x in feedback], "open_gap_count": open_count,
        "review_ready_gap_count": ready, "closed_gap_count": closed,
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return ResearchFeedbackReport(problem_id, priorities, feedback, open_count,
                                  ready, closed, _digest(payload))


def build_six_problem_feedback_portfolio(
    gaps_by_problem: dict[str, Iterable[ResearchGap]],
    evidence_by_problem: dict[str, Iterable[ResearchEvidence]],
):
    if set(gaps_by_problem) - set(OPEN_PROBLEM_IDS) or set(evidence_by_problem) - set(OPEN_PROBLEM_IDS):
        raise ValueError("portfolio mappings contain unknown problem IDs")
    rows = []
    for problem_id in OPEN_PROBLEM_IDS:
        gaps = tuple(gaps_by_problem.get(problem_id, ()))
        evidence = tuple(evidence_by_problem.get(problem_id, ()))
        report = build_research_feedback_report(problem_id, gaps, evidence)
        rows.append((problem_id, report.open_gap_count,
                     report.review_ready_gap_count, report.closed_gap_count,
                     report.report_sha256))
    payload = {"problem_reports": rows, "expected_problem_ids": OPEN_PROBLEM_IDS,
               "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
               "claim_state_mutated": False}
    return {"problem_reports": tuple(rows), "report_sha256": _digest(payload),
            "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
            "claim_state_mutated": False}
