# Millennium Problem Research Campaign Orchestration

## Purpose

Milestone 170 provides a portfolio registry for independent, problem-specific
research campaigns across the six open Millennium Prize Problems. Each campaign
uses the canonical `millennium_adapters` problem specification and research
tracks rather than applying one generic checklist to every field.

## Six open campaigns

- Riemann Hypothesis
- P versus NP
- Navier–Stokes existence and smoothness
- Yang–Mills existence and mass gap
- Hodge Conjecture
- Birch and Swinnerton-Dyer Conjecture

The Poincaré Conjecture is solved and is deliberately rejected as an active
open-problem campaign. It remains available through the existing adapter for
historical and positive-control research.

## Workflow

1. Create a portfolio registry.
2. Register a campaign with an exact statement ID/version/digest and source digest.
3. Generate problem-specific tracks and evidence criteria from its canonical adapter.
4. Update individual tracks with planning, progress, blockers, or evidence references.
5. Assess campaign coverage and build a cross-problem portfolio report.
6. Identify uncovered problems and blocked/incomplete tracks for subsequent work.

## State semantics

Track state `EVIDENCE_RECORDED` means a caller supplied a syntactically valid
SHA-256 evidence reference. It does not mean the evidence artifact was inspected,
reproduced, or accepted. Campaign and portfolio coverage measure recorded
workflow state, not mathematical progress toward a solution.

## Trust and proof boundaries

The orchestration layer does not launch agents, execute experiments, run Lean,
authenticate contributors, inspect evidence artifacts, or determine theorem
truth. Research questions and targets are supplied by the caller. Each campaign
preserves `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`,
and `claim_state_mutated=false`. No theorem or claim status is modified.
