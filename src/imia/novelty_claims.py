"""Versioned source records for the seven IMIA novelty hypotheses.

These records are hypotheses, not accepted findings. Loading them into a
NoveltyRegistry creates DRAFT claims only; evidence gates remain separate.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from imia.novelty_registry import NoveltyRegistry


@dataclass(frozen=True)
class NoveltyHypothesis:
    claim_id: str
    title: str
    statement: str
    prior_art_boundary: str
    prior_art_refs: tuple[str, ...]
    falsifiers: tuple[str, ...]
    component_refs: tuple[str, ...]
    required_evidence: tuple[str, ...]


NOVELTY_HYPOTHESES: tuple[NoveltyHypothesis, ...] = (
    NoveltyHypothesis(
        "N1",
        "Unified epistemic governance across workflows",
        "IMIA provides a common, explicit state-governance model that distinguishes proposals, evidence-supported findings, contradictions, counterexamples, missing evidence, verification, independent reproduction, human review, and acceptance across research and engineering workflows.",
        "Governance, audit logs, human approval, and provenance each exist in prior systems; the hypothesis concerns their integrated, dependency-aware use as a shared claim-state control plane.",
        ("PA-03", "PA-05", "PA-08", "PA-09"),
        (
            "Ordinary workflow baselines achieve equivalent invalid-promotion prevention, stale-evidence rejection, and audit reconstruction.",
            "State labels cannot be consistently enforced across modules.",
            "The implementation relies only on caller assertions without adequate verification.",
        ),
        ("TECT-X", "TIC", "scientific knowledge graph", "proof/evidence registries", "engineering-agent commit-bound evidence"),
        ("adversarial_transition_suite", "stale_revision_tests", "cross_workstream_tests", "independent_audit", "two_governance_baselines"),
    ),
    NoveltyHypothesis(
        "N2",
        "Target-relative gap analysis as research navigation",
        "TGA-Ω converts differences between a declared current system and target into typed, reviewable structural, conceptual, derivational, computational, and epistemic obligations that can guide follow-up research.",
        "Gap analysis, diagnostics, issue tracking, and scientific workflow planning are established; the hypothesis concerns traceable mapping from target-relative discrepancies to explicit obligations and later evidence.",
        ("PA-04", "PA-07", "PA-09"),
        (
            "Reviewers cannot reliably identify the same gaps.",
            "TGA does not improve recall, precision, or prioritization over expert issue lists and domain-specific baselines.",
            "Gap scores are presented as calibrated quantities without validation.",
        ),
        ("TGA-Ω", "TIC", "scientific-system contracts", "recursive gap decomposition"),
        ("blinded_expert_benchmark", "inter_rater_agreement", "precision_recall", "downstream_task_utility"),
    ),
    NoveltyHypothesis(
        "N3",
        "Open research frontier with bounded execution",
        "BURA-Ω permits an expanding research scope while requiring each execution cycle to remain finite, budgeted, policy-controlled, and auditable.",
        "Open-ended planning and bounded scheduling are known concepts; the hypothesis concerns coupling frontier expansion to evidence obligations and governed finite execution.",
        ("PA-01", "PA-02", "PA-07", "PA-08"),
        (
            "Frontier expansion produces no measurable improvement over a fixed queue under equal budgets.",
            "Resource limits can be bypassed.",
            "Plans are described as completed research.",
        ),
        ("BURA-Ω", "research frontier", "campaign orchestration", "execution and approval controls"),
        ("equal_budget_comparisons", "validated_findings_per_resource", "safe_stop_recovery_tests", "planned_vs_actual_records"),
    ),
    NoveltyHypothesis(
        "N4",
        "Research-to-evidence continuity and dependency revalidation",
        "IMIA preserves traceable links among research gaps, hypotheses, experiments, computational artifacts, formal proofs, claims, reviews, and dependency changes, enabling targeted revalidation.",
        "Provenance graphs and dependency systems are established; the hypothesis concerns end-to-end continuity across heterogeneous evidence types and claim-state consequences.",
        ("PA-04", "PA-05", "PA-06", "PA-09"),
        (
            "Auditors cannot reconstruct a claim's inputs and decisions.",
            "Stale dependencies are not detected.",
            "Replay cannot reproduce declared software artifacts.",
            "Graph links are mistaken for proof of source authenticity or scientific truth.",
        ),
        ("scientific knowledge graph", "TIC", "evidence registries", "experiment records", "Lean metadata", "dependency reconciliation"),
        ("blind_audit_reconstruction", "mutation_tests", "dependency_change_challenges", "independent_replay"),
    ),
    NoveltyHypothesis(
        "N5",
        "Formal and empirical assurance without evidence conflation",
        "IMIA coordinates formal proof artifacts and empirical evidence under one governance layer while preserving the different semantics and limits of each.",
        "Formal verification and laboratory automation are established independently; their coexistence in one architecture is not by itself novel.",
        ("PA-01", "PA-06", "PA-08"),
        (
            "Formal proof status is treated as empirical validation.",
            "Synthetic readings are treated as observations.",
            "Empirical evidence is treated as proof of a universal theorem.",
            "Statement fidelity or measurement provenance cannot be audited.",
        ),
        ("Lean/Mathlib adapters", "proof registries", "experiment specifications", "ALR-Ω", "TECT-X"),
        ("typed_cross_modal_fixtures", "adversarial_conflation_tests", "formal_statement_review", "separate_acceptance_criteria"),
    ),
    NoveltyHypothesis(
        "N6",
        "Cross-disciplinary structural transfer with receiving-domain validation",
        "IMIA's mapping workflow proposes structural correspondences while requiring explicit receiving-domain semantics, predictions, and independently sourced observations before accepting transfer claims.",
        "Ontology alignment, transfer learning, analogy, and cross-domain knowledge graphs are established; the hypothesis concerns explicit separation of structural resemblance from validated transfer.",
        ("PA-07", "PA-09"),
        (
            "Transfer claims are accepted from similarity alone.",
            "Held-out performance does not beat simple mapping baselines.",
            "False-transfer rates are unacceptable.",
        ),
        ("domain adapters", "source-to-target mappings", "compatibility triage", "receiving-domain hypotheses", "evidence links"),
        ("blinded_held_out_domain_pairs", "negative_controls", "expert_adjudication", "false_transfer_reporting", "receiving_domain_prediction"),
    ),
    NoveltyHypothesis(
        "N7",
        "Shared assurance contracts for scientific and engineering agents",
        "A common evidence lifecycle constrains research agents and software-engineering agents, binding outputs to exact revisions, policies, validation evidence, independent challenge, and human authorization.",
        "Agent orchestration, CI, sandboxing, and human approval are known; the hypothesis concerns shared assurance semantics and evidence-binding behavior across materially different agent domains.",
        ("PA-03", "PA-05", "PA-08"),
        (
            "Agents bypass assurance gates.",
            "Evidence is not bound to the correct workstream or revision.",
            "Independent review is not actually independent.",
            "Baseline agents achieve equivalent reliability at lower cost.",
        ),
        ("engineering-agent controller", "task event log", "commit-bound evidence", "campaign workstream contracts", "TECT-X transition gates"),
        ("cross_domain_adversarial_suite", "exact_head_stale_evidence_tests", "action_permission_audit", "independent_reproduction", "unsupported_action_rate"),
    ),
)


def register_novelty_hypotheses(
    registry: NoveltyRegistry,
    *,
    owner: str,
    hypotheses: Iterable[NoveltyHypothesis] = NOVELTY_HYPOTHESES,
) -> tuple[str, ...]:
    """Register supplied hypotheses as DRAFT claims; never attach evidence or promote."""
    if not isinstance(owner, str) or not owner.strip():
        raise ValueError("a non-empty claim owner is required")

    items = tuple(hypotheses)
    claim_ids: list[str] = []
    for hypothesis in items:
        if not isinstance(hypothesis, NoveltyHypothesis):
            raise ValueError("each hypothesis must be a NoveltyHypothesis")
        text_fields = (
            hypothesis.claim_id,
            hypothesis.title,
            hypothesis.statement,
            hypothesis.prior_art_boundary,
        )
        if any(not isinstance(value, str) or not value.strip() for value in text_fields):
            raise ValueError("hypothesis ID, title, statement, and prior-art boundary are required")
        for field_name in ("prior_art_refs", "falsifiers", "component_refs", "required_evidence"):
            values = getattr(hypothesis, field_name)
            if not values or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"hypothesis {field_name} must contain non-empty strings")
        claim_ids.append(hypothesis.claim_id)

    if len(claim_ids) != len(set(claim_ids)):
        raise ValueError("duplicate claim ID in hypothesis batch")

    # Preflight the complete batch before mutating the registry, so a late
    # collision cannot leave earlier hypotheses partially registered.
    for claim_id in claim_ids:
        try:
            registry.claim(claim_id)
        except KeyError:
            continue
        raise ValueError(f"duplicate claim: {claim_id}")

    for hypothesis in items:
        registry.register_claim(
            claim_id=hypothesis.claim_id,
            owner=owner,
            statement=hypothesis.statement,
            prior_art_boundary=hypothesis.prior_art_boundary,
            falsifiers=hypothesis.falsifiers,
            components=hypothesis.component_refs,
        )
    return tuple(claim_ids)
