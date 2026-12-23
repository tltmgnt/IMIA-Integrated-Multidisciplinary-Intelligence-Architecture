# IMIA Topological Intelligence Core (TIC)

## Purpose

TIC extends IMIA's existing observed-versus-target graph comparison into a
transparent, evidence-aware gap-prioritization and resolution-planning layer.
It coordinates with existing scientific contracts, evidence, uncertainty,
hypothesis and verification subsystems; it does not replace them.

## Implemented in this increment

- Stable gap identifiers for missing/unexpected nodes, missing/unexpected
  edges, and target-constraint mismatches.
- Configurable, validated 0-100 Gap Severity Index (GSI).
- Separate topology, constraint, evidence-deficiency, uncertainty and
  dependency-impact components.
- Explicit evidence states: unknown, linked and contradictory.
- Explicit unknown uncertainty/dependency states.
- Non-executing resolution plans with evidence, hypothesis, computation,
  formal-verification and independent-validation steps.
- Finite abstract simplicial-complex validation and Betti-number calculation
  over GF(2), using boundary-matrix ranks.
- Automated unit tests for scoring, evidence states, workflow safety,
  face closure and known homology examples.

## Gap Severity Index

For normalized components in [0, 1]:

GSI = 100 * (wT*T + wC*C + wE*E + wU*U + wD*D)

Default provisional weights are T=0.30, C=0.20, E=0.20, U=0.15, D=0.15.
Weights must be finite, non-negative and sum to one.

- T: symmetric target-relative structural discrepancy (missing and unexpected
  nodes/edges, normalized by combined observed/target structure size).
- C: fraction of constraint identifiers whose observed status differs from
  the explicitly supplied target status.
- E: fraction of reported gaps without linked supporting evidence. Contradictory
  evidence is surfaced separately and does not count as support.
- U: mean supplied per-gap uncertainty. Unknown uncertainty is conservatively
  represented as 1.0 and separately counted.
- D: mean supplied normalized downstream dependency impact. Unknown impact is
  represented as 0.0 and separately counted, avoiding invented dependencies.

The GSI is a prioritization heuristic, not a probability, confidence score,
universal scientific distance, or calibrated cross-domain measure. The target
must be explicitly supplied. A missing target edge means only that the
relationship is required by that target specification, not that it exists in
nature. Weights require domain-specific benchmark calibration before use.

## API

    from imia.tic import (
        GapWeights, analyze_topological_gaps, build_gap_resolution_plan,
        simplicial_betti_numbers,
    )

    report = analyze_topological_gaps(observed, target)
    plan = build_gap_resolution_plan(report)  # creates tasks; executes nothing

Optional mappings are keyed by stable gap ID: evidence_refs,
contradictory_evidence_refs, uncertainty, and dependency_impact. Numeric
inputs must be in [0, 1].

simplicial_betti_numbers requires a face-closed finite abstract simplicial
complex. It computes ordinary homology over GF(2); it is not a persistence
filtration and does not implement persistent homology, manifolds, curvature,
category-theoretic translation, or general geometric inference.

## Scientific-state and safety boundaries

TIC never changes claim states, accepts hypotheses, establishes causality,
authenticates evidence, validates experimental truth, runs laboratory
experiments, or executes arbitrary code. Formal verification remains the
responsibility of the existing formal verification subsystem and review policy.
A plan is a proposed work queue, not an autonomous agent.

## Roadmap (not implemented by this increment)

1. Persistent homology with a pinned, reviewed backend and reference fixtures.
2. Domain-specific target contracts and calibrated benchmark suites.
3. Evidence adapters with source authentication and contradiction review.
4. Validated uncertainty models and calibration evaluation.
5. Cross-domain semantic mappings with explicit preservation rules.
6. Causal inference with declared assumptions and intervention data.
7. Human-approved orchestration adapters for bounded simulation and formal checks.
8. Independent benchmark reports, including blinded defect-injection tests.
