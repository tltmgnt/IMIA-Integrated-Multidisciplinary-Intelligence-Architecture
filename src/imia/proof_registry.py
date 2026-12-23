"""Auditable theorem, assumption, and dependency registry.

Dependencies are directed from prerequisite to dependent artifact. Cycles are
reported but traversal remains finite and deterministic; users must resolve
whether a cycle represents mutual dependence or a modeling error.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Iterable


CLAIM_STATES = frozenset({
    "PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
    "REJECTED", "INCONCLUSIVE", "FURTHER_TESTING",
})
ASSUMPTION_STATES = frozenset({"ACTIVE", "CHALLENGED", "REJECTED", "RETIRED"})
REOPENABLE_STATES = frozenset({"SUPPORTED", "REPRODUCED"})


@dataclass(frozen=True)
class Claim:
    id: str
    statement: str
    status: str = "PROPOSED"
    evidence_ids: tuple[str, ...] = ()
    provenance: tuple[str, ...] = ()


@dataclass(frozen=True)
class Assumption:
    id: str
    statement: str
    status: str = "ACTIVE"
    provenance: tuple[str, ...] = ()


@dataclass(frozen=True, order=True)
class Dependency:
    prerequisite_id: str
    dependent_id: str
    relation: str = "depends_on"


@dataclass(frozen=True)
class FormalCheckEvidence:
    id: str
    claim_id: str
    theorem_name: str
    formal_check_status: str
    artifact_sha256: str
    record: dict[str, object]


@dataclass(frozen=True)
class AxiomAuditEvidence:
    id: str
    formal_check_id: str
    status: str
    source_sha256: str
    audit_sha256: str
    axioms: tuple[str, ...] = ()
    policy_status: str = "NOT_ASSESSED"
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class TheoremClaimTraceability:
    id: str
    claim_id: str
    formal_check_id: str
    decision: str
    statement_match: bool
    reviewer: str
    review_record_id: str
    mapping_rationale: str
    assumption_ids: tuple[str, ...]
    artifact_sha256: str


@dataclass(frozen=True)
class IndependentReproductionEvidence:
    id: str
    primary_environment_id: str
    independent_environment_id: str
    status: str
    source_sha256: str
    comparison_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class KernelConsensusEvidence:
    id: str
    status: str
    environment_ids: tuple[str, ...]
    source_sha256: str
    consensus_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class AdversarialChallengeEvidence:
    id: str
    status: str
    source_sha256: str
    plan_sha256: str
    result_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class CounterexampleSearchEvidence:
    id: str
    claim_id: str
    status: str
    specification_sha256: str
    result_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class CounterexampleMinimizationEvidence:
    id: str
    claim_id: str
    status: str
    specification_sha256: str
    result_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ConjectureRefinementEvidence:
    id: str
    parent_claim_id: str
    status: str
    source_sha256: str
    refinement_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class InvariantDiscoveryEvidence:
    id: str
    claim_id: str
    status: str
    source_sha256: str
    result_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ConjectureCompetitionEvidence:
    id: str
    claim_id: str
    status: str
    source_sha256: str
    competition_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class TheorySynthesisEvidence:
    id: str
    claim_id: str
    status: str
    source_sha256: str
    synthesis_sha256: str
    record: dict[str, object] = field(default_factory=dict)


@dataclass
class ProofRegistry:
    claims: list[Claim] = field(default_factory=list)
    assumptions: list[Assumption] = field(default_factory=list)
    dependencies: list[Dependency] = field(default_factory=list)
    formal_checks: list[FormalCheckEvidence] = field(default_factory=list)
    traceability_reviews: list[TheoremClaimTraceability] = field(default_factory=list)
    axiom_audits: list[AxiomAuditEvidence] = field(default_factory=list)
    independent_reproductions: list[IndependentReproductionEvidence] = field(default_factory=list)
    kernel_consensus: list[KernelConsensusEvidence] = field(default_factory=list)
    adversarial_challenges: list[AdversarialChallengeEvidence] = field(default_factory=list)
    counterexample_searches: list[CounterexampleSearchEvidence] = field(default_factory=list)
    counterexample_minimizations: list[CounterexampleMinimizationEvidence] = field(default_factory=list)
    conjecture_refinements: list[ConjectureRefinementEvidence] = field(default_factory=list)
    invariant_discoveries: list[InvariantDiscoveryEvidence] = field(default_factory=list)
    conjecture_competitions: list[ConjectureCompetitionEvidence] = field(default_factory=list)
    theory_syntheses: list[TheorySynthesisEvidence] = field(default_factory=list)

    def validate(self) -> list[str]:
        """Return deterministic structural errors; cycles are not silently hidden."""
        errors: list[str] = []
        claim_ids = [item.id for item in self.claims]
        assumption_ids = [item.id for item in self.assumptions]
        all_ids = claim_ids + assumption_ids
        if any(not item.strip() for item in all_ids):
            errors.append("artifact ids must not be empty")
        if len(all_ids) != len(set(all_ids)):
            errors.append("artifact ids must be globally unique")
        for claim in self.claims:
            if claim.status not in CLAIM_STATES:
                errors.append(f"invalid claim status: {claim.id}")
            if not claim.statement.strip():
                errors.append(f"claim statement must not be empty: {claim.id}")
        for assumption in self.assumptions:
            if assumption.status not in ASSUMPTION_STATES:
                errors.append(f"invalid assumption status: {assumption.id}")
            if not assumption.statement.strip():
                errors.append(f"assumption statement must not be empty: {assumption.id}")
        claim_id_set = set(claim_ids)
        formal_check_ids = [item.id for item in self.formal_checks]
        if len(formal_check_ids) != len(set(formal_check_ids)):
            errors.append("formal-check evidence ids must be unique")
        for item in self.formal_checks:
            if not item.id.strip():
                errors.append("formal-check evidence id must not be empty")
            if item.claim_id not in claim_id_set:
                errors.append(f"formal-check evidence references unknown claim: {item.id}")
            if item.formal_check_status not in {
                "FORMAL_CHECK_PASSED", "FORMAL_CHECK_FAILED", "FORMAL_CHECK_NOT_RUN"
            }:
                errors.append(f"invalid formal-check status: {item.id}")
            if len(item.artifact_sha256) != 64 or any(
                char not in "0123456789abcdef" for char in item.artifact_sha256.lower()
            ):
                errors.append(f"invalid formal-check artifact hash: {item.id}")
        axiom_audit_ids = [item.id for item in self.axiom_audits]
        if len(axiom_audit_ids) != len(set(axiom_audit_ids)):
            errors.append("axiom-audit evidence ids must be unique")
        formal_by_id = {item.id: item for item in self.formal_checks}
        for item in self.axiom_audits:
            if not item.id.strip():
                errors.append("axiom-audit evidence id must not be empty")
            check = formal_by_id.get(item.formal_check_id)
            if check is None:
                errors.append(f"axiom audit references unknown formal check: {item.id}")
            elif check.artifact_sha256 != item.source_sha256:
                errors.append(f"axiom audit source/formal-check hash mismatch: {item.id}")
            if item.status not in {"AXIOM_AUDIT_COMPLETE", "AXIOM_AUDIT_FAILED", "AXIOM_AUDIT_NOT_RUN", "AXIOM_AUDIT_TIMEOUT", "AXIOM_AUDIT_EXECUTION_ERROR", "AXIOM_AUDIT_UNPARSED"}:
                errors.append(f"invalid axiom-audit status: {item.id}")
            for digest in (item.source_sha256, item.audit_sha256):
                if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest.lower()):
                    errors.append(f"invalid axiom-audit digest: {item.id}")
        reproduction_ids = [item.id for item in self.independent_reproductions]
        if len(reproduction_ids) != len(set(reproduction_ids)):
            errors.append("independent-reproduction evidence ids must be unique")
        for item in self.independent_reproductions:
            if not item.id.strip() or not item.primary_environment_id.strip() or not item.independent_environment_id.strip():
                errors.append(f"independent-reproduction metadata must not be empty: {item.id}")
            if item.primary_environment_id == item.independent_environment_id:
                errors.append(f"independent reproduction requires distinct environments: {item.id}")
            if item.status not in {"INDEPENDENT_REPRODUCTION_MATCH", "REPRODUCTION_MISMATCH", "DEPENDENCY_ENVIRONMENT_MISMATCH", "REPRODUCTION_INCOMPLETE", "TOOLCHAIN_UNAVAILABLE", "ATTESTATION_INVALID", "INDEPENDENCE_NOT_ESTABLISHED", "AXIOM_SET_DISAGREEMENT"}:
                errors.append(f"invalid independent-reproduction status: {item.id}")
            for digest in (item.source_sha256, item.comparison_sha256):
                if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest.lower()):
                    errors.append(f"invalid independent-reproduction digest: {item.id}")
        consensus_ids = [item.id for item in self.kernel_consensus]
        if len(consensus_ids) != len(set(consensus_ids)):
            errors.append("kernel-consensus evidence ids must be unique")
        for item in self.kernel_consensus:
            if not item.id.strip() or len(item.environment_ids) < 2:
                errors.append(f"kernel-consensus metadata must be complete: {item.id}")
            if len(item.environment_ids) != len(set(item.environment_ids)):
                errors.append(f"kernel consensus requires distinct environment identifiers: {item.id}")
            if item.status not in {"KERNEL_CONSENSUS_MATCH", "CONSENSUS_INCOMPLETE", "SOURCE_DISAGREEMENT", "ENVIRONMENT_DRIFT", "KERNEL_CHECK_DISAGREEMENT", "AXIOM_SET_DISAGREEMENT"}:
                errors.append(f"invalid kernel-consensus status: {item.id}")
            for digest in (item.source_sha256, item.consensus_sha256):
                if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest.lower()):
                    errors.append(f"invalid kernel-consensus digest: {item.id}")
        challenge_ids = [item.id for item in self.adversarial_challenges]
        if len(challenge_ids) != len(set(challenge_ids)):
            errors.append('adversarial-challenge evidence ids must be unique')
        challenge_statuses = {'CHALLENGE_SURVIVED_BOUNDED_TESTS', 'CHALLENGE_COUNTEREXAMPLE_FOUND', 'CHALLENGE_PROOF_INVALIDATED', 'CHALLENGE_INCOMPLETE', 'CHALLENGE_NOT_RUN', 'CHALLENGE_REQUIRES_HUMAN_REVIEW'}
        for item in self.adversarial_challenges:
            if not item.id.strip() or item.status not in challenge_statuses:
                errors.append(f'invalid adversarial-challenge metadata: {item.id}')
            for digest in (item.source_sha256, item.plan_sha256, item.result_sha256):
                if len(digest) != 64 or any(ch not in '0123456789abcdef' for ch in digest.lower()):
                    errors.append(f'invalid adversarial-challenge digest: {item.id}')
        search_ids = [item.id for item in self.counterexample_searches]
        if len(search_ids) != len(set(search_ids)):
            errors.append('counterexample-search evidence ids must be unique')
        search_statuses = {'COUNTEREXAMPLE_FOUND', 'NO_COUNTEREXAMPLE_WITHIN_BOUNDS', 'SEARCH_INCOMPLETE', 'SEARCH_INVALID'}
        for item in self.counterexample_searches:
            if not item.id.strip() or item.status not in search_statuses:
                errors.append(f'invalid counterexample-search metadata: {item.id}')
            if item.claim_id and item.claim_id not in claim_id_set:
                errors.append(f'counterexample search references unknown claim: {item.id}')
            for digest in (item.specification_sha256, item.result_sha256):
                if len(digest) != 64 or any(ch not in '0123456789abcdef' for ch in digest.lower()):
                    errors.append(f'invalid counterexample-search digest: {item.id}')
        minimization_ids = [item.id for item in self.counterexample_minimizations]
        if len(minimization_ids) != len(set(minimization_ids)):
            errors.append("counterexample-minimization evidence ids must be unique")
        for item in self.counterexample_minimizations:
            if not item.id.strip() or item.status not in {"MINIMIZED_COUNTEREXAMPLE_FOUND", "MINIMIZATION_NOT_IMPROVED", "MINIMIZATION_INCOMPLETE"}:
                errors.append(f"invalid counterexample-minimization metadata: {item.id}")
            if item.claim_id and item.claim_id not in claim_id_set:
                errors.append(f"counterexample minimization references unknown claim: {item.id}")
            for digest in (item.specification_sha256, item.result_sha256):
                if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                    errors.append(f"invalid counterexample-minimization digest: {item.id}")
        refinement_ids = [item.id for item in self.conjecture_refinements]
        if len(refinement_ids) != len(set(refinement_ids)):
            errors.append("conjecture-refinement evidence ids must be unique")
        for item in self.conjecture_refinements:
            if not item.id.strip() or item.status not in {"REFINEMENT_CANDIDATE_GENERATED", "REFINEMENT_REJECTED_BY_BOUNDED_SEARCH", "REFINEMENT_SURVIVES_BOUNDED_SEARCH", "REFINEMENT_REQUIRES_REVIEW"}:
                errors.append(f"invalid conjecture-refinement metadata: {item.id}")
            if item.parent_claim_id and item.parent_claim_id not in claim_id_set:
                errors.append(f"conjecture refinement references unknown parent claim: {item.id}")
            for digest in (item.source_sha256, item.refinement_sha256):
                if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                    errors.append(f"invalid conjecture-refinement digest: {item.id}")
        invariant_ids = [item.id for item in self.invariant_discoveries]
        if len(invariant_ids) != len(set(invariant_ids)):
            errors.append("invariant-discovery evidence ids must be unique")
        invariant_statuses = {"CANDIDATES_DISCOVERED", "NO_CANDIDATES_FOUND", "EXPANDED_DOMAIN_MISMATCH", "EXPANDED_DOMAIN_SURVIVAL", "EXPANDED_DOMAIN_INCOMPLETE", "DISCOVERY_REQUIRES_REVIEW"}
        for item in self.invariant_discoveries:
            if not item.id.strip() or item.status not in invariant_statuses:
                errors.append(f"invalid invariant-discovery metadata: {item.id}")
            if item.claim_id not in claim_id_set:
                errors.append(f"invariant discovery references unknown claim: {item.id}")
            for digest in (item.source_sha256, item.result_sha256):
                if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                    errors.append(f"invalid invariant-discovery digest: {item.id}")
        theory_ids = [item.id for item in self.theory_syntheses]
        if len(theory_ids) != len(set(theory_ids)):
            errors.append("theory-synthesis evidence ids must be unique")
        theory_statuses = {"THEORIES_SYNTHESIZED", "NO_SURVIVING_CANDIDATES"}
        for item in self.theory_syntheses:
            if not item.id.strip() or item.status not in theory_statuses:
                errors.append(f"invalid theory-synthesis metadata: {item.id}")
            if item.claim_id not in claim_id_set:
                errors.append(f"theory synthesis references unknown claim: {item.id}")
            for digest in (item.source_sha256, item.synthesis_sha256):
                if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                    errors.append(f"invalid theory-synthesis digest: {item.id}")
        competition_ids = [item.id for item in self.conjecture_competitions]
        if len(competition_ids) != len(set(competition_ids)):
            errors.append("conjecture-competition evidence ids must be unique")
        competition_statuses = {"COMPETITION_COMPLETE", "NO_CANDIDATES", "COMPETITION_INCOMPLETE", "REQUIRES_HUMAN_REVIEW"}
        for item in self.conjecture_competitions:
            if not item.id.strip() or item.status not in competition_statuses:
                errors.append(f"invalid conjecture-competition metadata: {item.id}")
            if item.claim_id not in claim_id_set:
                errors.append(f"conjecture competition references unknown claim: {item.id}")
            for digest in (item.source_sha256, item.competition_sha256):
                if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                    errors.append(f"invalid conjecture-competition digest: {item.id}")
        traceability_ids = [item.id for item in self.traceability_reviews]
        if len(traceability_ids) != len(set(traceability_ids)):
            errors.append("traceability review ids must be unique")
        formal_by_id = {item.id: item for item in self.formal_checks}
        assumption_id_set = set(assumption_ids)
        for item in self.traceability_reviews:
            if not item.id.strip() or not item.reviewer.strip() or not item.review_record_id.strip():
                errors.append(f"traceability review metadata must not be empty: {item.id}")
            if item.decision not in {"APPROVED", "REJECTED", "NEEDS_REVIEW"}:
                errors.append(f"invalid traceability decision: {item.id}")
            if item.claim_id not in claim_id_set:
                errors.append(f"traceability review references unknown claim: {item.id}")
            check = formal_by_id.get(item.formal_check_id)
            if check is None:
                errors.append(f"traceability review references unknown formal check: {item.id}")
            elif check.claim_id != item.claim_id:
                errors.append(f"traceability review claim/formal-check mismatch: {item.id}")
            if not set(item.assumption_ids).issubset(assumption_id_set):
                errors.append(f"traceability review references unknown assumption: {item.id}")
            if len(item.artifact_sha256) != 64 or any(char not in "0123456789abcdef" for char in item.artifact_sha256.lower()):
                errors.append(f"invalid traceability artifact hash: {item.id}")
        known = set(all_ids)
        seen: set[tuple[str, str, str]] = set()
        for edge in self.dependencies:
            key = (edge.prerequisite_id, edge.dependent_id, edge.relation)
            if key in seen:
                errors.append(
                    f"duplicate dependency: {edge.prerequisite_id}->{edge.dependent_id}"
                )
            seen.add(key)
            if edge.prerequisite_id not in known:
                errors.append(f"unknown prerequisite: {edge.prerequisite_id}")
            if edge.dependent_id not in known:
                errors.append(f"unknown dependent: {edge.dependent_id}")
            if not edge.relation.strip():
                errors.append("dependency relation must not be empty")
        return sorted(errors)

    def downstream_impact(self, changed_id: str) -> tuple[str, ...]:
        """Return all direct and indirect dependents in deterministic BFS order."""
        known = {item.id for item in self.claims} | {item.id for item in self.assumptions}
        if changed_id not in known:
            raise KeyError(f"unknown artifact: {changed_id}")
        adjacency: dict[str, set[str]] = {}
        for edge in self.dependencies:
            adjacency.setdefault(edge.prerequisite_id, set()).add(edge.dependent_id)
        visited = {changed_id}
        queue = [changed_id]
        impact: list[str] = []
        while queue:
            current = queue.pop(0)
            for dependent in sorted(adjacency.get(current, ())):
                if dependent not in visited:
                    visited.add(dependent)
                    impact.append(dependent)
                    queue.append(dependent)
        return tuple(impact)

    def invalidation_report(self, changed_id: str) -> dict[str, object]:
        """Describe impact and proposed reopenings without mutating registry state."""
        impact = self.downstream_impact(changed_id)
        claims = {claim.id: claim for claim in self.claims}
        reopen = sorted(
            item_id for item_id in impact
            if item_id in claims and claims[item_id].status in REOPENABLE_STATES
        )
        return {
            "changed_artifact": changed_id,
            "direct_dependents": sorted(
                edge.dependent_id for edge in self.dependencies
                if edge.prerequisite_id == changed_id
            ),
            "all_downstream_dependents": list(impact),
            "claims_to_reopen": reopen,
            "proposed_status": "UNDER_REVIEW",
            "mutated": False,
        }

    def invalidate_downstream(self, changed_id: str) -> "ProofRegistry":
        """Return a copy with supported/reproduced downstream claims reopened."""
        report = self.invalidation_report(changed_id)
        reopen = set(report["claims_to_reopen"])
        return ProofRegistry(
            claims=[
                Claim(
                    id=item.id,
                    statement=item.statement,
                    status="UNDER_REVIEW" if item.id in reopen else item.status,
                    evidence_ids=item.evidence_ids,
                    provenance=item.provenance,
                )
                for item in self.claims
            ],
            assumptions=list(self.assumptions),
            dependencies=list(self.dependencies),
            formal_checks=list(self.formal_checks),
            traceability_reviews=list(self.traceability_reviews),
            axiom_audits=list(self.axiom_audits),
            independent_reproductions=list(self.independent_reproductions),
            kernel_consensus=list(self.kernel_consensus),
            adversarial_challenges=list(self.adversarial_challenges),
            counterexample_searches=list(self.counterexample_searches),
            counterexample_minimizations=list(self.counterexample_minimizations),
            conjecture_refinements=list(self.conjecture_refinements),
            invariant_discoveries=list(self.invariant_discoveries),
            conjecture_competitions=list(self.conjecture_competitions),
            theory_syntheses=list(self.theory_syntheses),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "claims": [asdict(item) for item in self.claims],
            "assumptions": [asdict(item) for item in self.assumptions],
            "dependencies": [asdict(item) for item in sorted(self.dependencies)],
            "formal_checks": [asdict(item) for item in sorted(self.formal_checks, key=lambda x: x.id)],
            "traceability_reviews": [asdict(item) for item in sorted(self.traceability_reviews, key=lambda x: x.id)],
            "axiom_audits": [asdict(item) for item in sorted(self.axiom_audits, key=lambda x: x.id)],
            "independent_reproductions": [asdict(item) for item in sorted(self.independent_reproductions, key=lambda x: x.id)],
            "kernel_consensus": [{**asdict(item), "environment_ids": list(item.environment_ids)} for item in sorted(self.kernel_consensus, key=lambda x: x.id)],
            "adversarial_challenges": [asdict(item) for item in sorted(self.adversarial_challenges, key=lambda x: x.id)],
            "counterexample_searches": [asdict(item) for item in sorted(self.counterexample_searches, key=lambda x: x.id)],
            "counterexample_minimizations": [asdict(item) for item in sorted(self.counterexample_minimizations, key=lambda x: x.id)],
            "conjecture_refinements": [asdict(item) for item in sorted(self.conjecture_refinements, key=lambda x: x.id)],
            "invariant_discoveries": [asdict(item) for item in sorted(self.invariant_discoveries, key=lambda x: x.id)],
            "conjecture_competitions": [asdict(item) for item in sorted(self.conjecture_competitions, key=lambda x: x.id)],
            "theory_syntheses": [asdict(item) for item in sorted(self.theory_syntheses, key=lambda x: x.id)],
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "ProofRegistry":
        return cls(
            claims=[
                Claim(
                    id=item["id"], statement=item["statement"],
                    status=item.get("status", "PROPOSED"),
                    evidence_ids=tuple(item.get("evidence_ids", ())),
                    provenance=tuple(item.get("provenance", ())),
                )
                for item in data.get("claims", [])
            ],
            assumptions=[
                Assumption(
                    id=item["id"], statement=item["statement"],
                    status=item.get("status", "ACTIVE"),
                    provenance=tuple(item.get("provenance", ())),
                )
                for item in data.get("assumptions", [])
            ],
            dependencies=[
                Dependency(**item) for item in data.get("dependencies", [])
            ],
            formal_checks=[
                FormalCheckEvidence(**item) for item in data.get("formal_checks", [])
            ],
            traceability_reviews=[
                TheoremClaimTraceability(**{**item, "assumption_ids": tuple(item.get("assumption_ids", ()))})
                for item in data.get("traceability_reviews", [])
            ],
            axiom_audits=[
                AxiomAuditEvidence(**{**item, "axioms": tuple(item.get("axioms", ()))})
                for item in data.get("axiom_audits", [])
            ],
            independent_reproductions=[IndependentReproductionEvidence(**item) for item in data.get("independent_reproductions", [])],
            kernel_consensus=[KernelConsensusEvidence(**{**item, "environment_ids": tuple(item.get("environment_ids", ()))}) for item in data.get("kernel_consensus", [])],
            adversarial_challenges=[AdversarialChallengeEvidence(**item) for item in data.get("adversarial_challenges", [])],
            counterexample_searches=[CounterexampleSearchEvidence(**item) for item in data.get("counterexample_searches", [])],
            counterexample_minimizations=[CounterexampleMinimizationEvidence(**item) for item in data.get("counterexample_minimizations", [])],
            conjecture_refinements=[ConjectureRefinementEvidence(**item) for item in data.get("conjecture_refinements", [])],
            invariant_discoveries=[InvariantDiscoveryEvidence(**item) for item in data.get("invariant_discoveries", [])],
            conjecture_competitions=[ConjectureCompetitionEvidence(**item) for item in data.get("conjecture_competitions", [])],
            theory_syntheses=[TheorySynthesisEvidence(**item) for item in data.get("theory_syntheses", [])],
        )
