"""Milestone 224: independent mathematical hypothesis challenge gate.

Challenge survival is not proof verification or theorem acceptance. Reviewer and
evidence references are caller-supplied identifiers, not authenticated identities.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from imia.cross_problem_discovery_intelligence_221 import DiscoveryPortfolio, validate_discovery_portfolio
from imia.discovery_quality_assurance_222 import DiscoveryQualityPortfolio, validate_quality_portfolio

CHALLENGE_OUTCOMES = frozenset({
    "SURVIVES_CHALLENGE", "COUNTEREXAMPLE_FOUND", "ASSUMPTION_FAILURE",
    "INCONCLUSIVE", "BLOCKED",
})

def _jsonable(value: object) -> object:
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    return value

def _digest(value: object) -> str:
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def _strings(value: tuple[str, ...], name: str, *, required: bool = False) -> None:
    if not isinstance(value, tuple) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise ValueError(f"{name} must be a tuple of non-empty strings")
    if required and not value:
        raise ValueError(f"{name} must not be empty")

@dataclass(frozen=True)
class HypothesisChallengeDossier:
    hypothesis_id: str
    formal_statement: str
    definitions_and_domain: str
    assumptions: tuple[str, ...]
    prior_result_refs: tuple[str, ...]
    adversarial_construction_refs: tuple[str, ...]
    boundary_case_refs: tuple[str, ...]
    challenge_protocol: str
    independent_reviewer_ref: str
    independence_attestation_ref: str
    outcome: str
    evidence_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...] = ()
    assumption_failure_refs: tuple[str, ...] = ()
    blocker_notes: tuple[str, ...] = ()

    def validate(self) -> "HypothesisChallengeDossier":
        for name in ("hypothesis_id", "formal_statement", "definitions_and_domain",
                     "challenge_protocol", "independent_reviewer_ref",
                     "independence_attestation_ref"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"{name} must be a string")
        for name in ("assumptions", "prior_result_refs", "adversarial_construction_refs",
                     "boundary_case_refs", "evidence_refs", "counterexample_refs",
                     "assumption_failure_refs", "blocker_notes"):
            _strings(getattr(self, name), name)
        if self.outcome not in CHALLENGE_OUTCOMES:
            raise ValueError("unsupported challenge outcome")
        if self.outcome == "COUNTEREXAMPLE_FOUND" and not self.counterexample_refs:
            raise ValueError("counterexample outcome requires counterexample references")
        if self.outcome == "ASSUMPTION_FAILURE" and not self.assumption_failure_refs:
            raise ValueError("assumption-failure outcome requires failure references")
        if self.outcome in {"SURVIVES_CHALLENGE", "COUNTEREXAMPLE_FOUND", "ASSUMPTION_FAILURE"} and not self.evidence_refs:
            raise ValueError("completed challenge outcome requires evidence references")
        return self

@dataclass(frozen=True)
class ChallengeAssessment:
    hypothesis_id: str
    target_problem_id: str
    outcome: str
    gate_passed: bool
    blockers: tuple[str, ...]
    remediation_tasks: tuple[str, ...]
    reviewer_ref: str
    evidence_refs: tuple[str, ...]
    counterexample_refs: tuple[str, ...]
    assumption_failure_refs: tuple[str, ...]
    interpretation: str

@dataclass(frozen=True)
class IndependentChallengePortfolio:
    source_discovery_sha256: str
    source_quality_sha256: str
    assessments: tuple[ChallengeAssessment, ...]
    eligible_hypothesis_ids: tuple[str, ...]
    challenged_hypothesis_ids: tuple[str, ...]
    blocked_hypothesis_ids: tuple[str, ...]
    missing_challenge_ids: tuple[str, ...]
    outcome_counts: tuple[tuple[str, int], ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    portfolio_sha256: str

def _gate_blockers(dossier: HypothesisChallengeDossier) -> tuple[str, ...]:
    blockers = list(dossier.blocker_notes)
    required = (
        ("formal_statement", dossier.formal_statement),
        ("definitions_and_domain", dossier.definitions_and_domain),
        ("challenge_protocol", dossier.challenge_protocol),
        ("independent_reviewer_ref", dossier.independent_reviewer_ref),
        ("independence_attestation_ref", dossier.independence_attestation_ref),
    )
    blockers.extend(f"MISSING:{name}" for name, value in required if not value.strip())
    for name, values in (
        ("prior_result_refs", dossier.prior_result_refs),
        ("adversarial_construction_refs", dossier.adversarial_construction_refs),
        ("boundary_case_refs", dossier.boundary_case_refs),
    ):
        if not values:
            blockers.append(f"MISSING:{name}")
    if dossier.outcome in {"SURVIVES_CHALLENGE", "COUNTEREXAMPLE_FOUND", "ASSUMPTION_FAILURE"} and not dossier.evidence_refs:
        blockers.append("MISSING:evidence_refs")
    return tuple(dict.fromkeys(blockers))

def build_independent_challenge_portfolio(
    discovery: DiscoveryPortfolio,
    quality: DiscoveryQualityPortfolio,
    dossiers: Iterable[HypothesisChallengeDossier],
) -> IndependentChallengePortfolio:
    validate_discovery_portfolio(discovery)
    validate_quality_portfolio(quality)
    if quality.source_portfolio_sha256 != discovery.portfolio_sha256:
        raise ValueError("quality portfolio does not match discovery portfolio")
    hypotheses = {h.hypothesis_id: h for h in discovery.hypotheses}
    reviews = {r.hypothesis_id: r for r in quality.reviews}
    eligible = set(quality.accepted_for_test_ids)
    rows = tuple(dossiers)
    seen: set[str] = set()
    assessments: list[ChallengeAssessment] = []
    for dossier in rows:
        dossier.validate()
        hid = dossier.hypothesis_id
        if hid in seen:
            raise ValueError("duplicate challenge dossier")
        seen.add(hid)
        if hid not in eligible:
            raise ValueError("only ACCEPT_FOR_TEST hypotheses may enter independent challenge")
        hypothesis = hypotheses.get(hid)
        review = reviews.get(hid)
        if hypothesis is None or review is None:
            raise ValueError("challenge source hypothesis or review is missing")
        if dossier.outcome == "BLOCKED":
            blockers = tuple(dict.fromkeys(dossier.blocker_notes or ("CHALLENGE_REPORTED_BLOCKED",)))
        else:
            blockers = _gate_blockers(dossier)
        passed = not blockers and dossier.outcome != "BLOCKED"
        outcome = dossier.outcome if passed else "BLOCKED"
        remediation = tuple(f"Resolve {item} with a new, reviewable evidence reference." for item in blockers)
        interpretation = {
            "SURVIVES_CHALLENGE": "Survived the recorded challenge protocol only; not a proof.",
            "COUNTEREXAMPLE_FOUND": "A recorded counterexample challenges the stated hypothesis; scope revision is required.",
            "ASSUMPTION_FAILURE": "At least one recorded assumption failed; revise or withdraw the hypothesis.",
            "INCONCLUSIVE": "The challenge did not discriminate the hypothesis; design a stronger test.",
            "BLOCKED": "Required challenge materials or independent-review conditions are missing.",
        }[outcome]
        assessments.append(ChallengeAssessment(
            hid, hypothesis.target_problem_id, outcome, passed, blockers, remediation,
            dossier.independent_reviewer_ref, dossier.evidence_refs,
            dossier.counterexample_refs, dossier.assumption_failure_refs, interpretation,
        ))
    missing = tuple(sorted(eligible - seen))
    counts = tuple((state, sum(a.outcome == state for a in assessments))
                   for state in sorted(CHALLENGE_OUTCOMES))
    fields = dict(
        source_discovery_sha256=discovery.portfolio_sha256,
        source_quality_sha256=quality.portfolio_sha256,
        assessments=tuple(assessments),
        eligible_hypothesis_ids=tuple(sorted(eligible)),
        challenged_hypothesis_ids=tuple(sorted(seen)),
        blocked_hypothesis_ids=tuple(a.hypothesis_id for a in assessments if a.outcome == "BLOCKED"),
        missing_challenge_ids=missing,
        outcome_counts=counts,
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return IndependentChallengePortfolio(**fields, portfolio_sha256=_digest(fields))

def validate_independent_challenge_portfolio(portfolio: IndependentChallengePortfolio) -> bool:
    if not isinstance(portfolio, IndependentChallengePortfolio):
        raise ValueError("IndependentChallengePortfolio required")
    if (portfolio.proof_validity, portfolio.theorem_resolution, portfolio.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("challenge assessment cannot promote proof or theorem state")
    ids = [a.hypothesis_id for a in portfolio.assessments]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate challenge assessment")
    if any(a.outcome == "SURVIVES_CHALLENGE" and not a.gate_passed for a in portfolio.assessments):
        raise ValueError("challenge cannot survive with failed gate")
    payload = {k: v for k, v in asdict(portfolio).items() if k != "portfolio_sha256"}
    if _digest(payload) != portfolio.portfolio_sha256:
        raise ValueError("challenge portfolio digest mismatch")
    return True
