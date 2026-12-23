# IMIA Topological Intelligence Core (TIC)

This document describes the additive TIC implementation. It extends the
existing target-relative graph analysis with stable gap records, configurable
gap scoring, explicit evidence and uncertainty coverage, a non-executing
resolution plan, and finite simplicial homology diagnostics.

## Implemented

- Stable records for missing/unexpected nodes and edges, plus constraint mismatches.
- Configurable 0-100 Gap Severity Index with weights validated to sum to one.
- Separate topology, constraint, evidence-deficiency, uncertainty and
  dependency-impact components.
- Explicit evidence states: unknown, linked and contradictory.
- Explicit unknown uncertainty/dependency states rather than fabricated values.
- Non-executing research plans with evidence, hypothesis, computation, formal
  verification and independent validation steps.
- Finite abstract simplicial-complex validation and Betti numbers over GF(2).
- Integration into `run_analysis`, preserving the existing gap report and
  hypothesis output while adding TIC report and plan fields.

## GSI

`GSI = 100 * (wT*T + wC*C + wE*E + wU*U + wD*D)`

Default provisional weights: T=0.30, C=0.20, E=0.20, U=0.15, D=0.15.
Every component is normalized to [0, 1]. Weights must be finite, non-negative
and sum to one.

- T measures symmetric target-relative structural discrepancy.
- C measures target constraint-status mismatches.
- E measures gaps without linked supporting evidence. Contradictions are
  reported separately and do not count as support.
- U averages supplied per-gap uncertainty. Unknown uncertainty is conservatively
  scored as 1.0 and separately counted.
- D averages supplied normalized downstream impact. Unknown impact is scored
  as 0.0 and separately counted to avoid inventing dependency relations.

This is a prioritization heuristic, not a probability, confidence score,
universal scientific distance, or cross-domain calibrated metric. The target
must be explicitly supplied. A missing target edge does not prove that the
relationship exists in nature.

## API

```python
from imia.tic import (
    GapWeights, analyze_topological_gaps, build_gap_resolution_plan,
    simplicial_betti_numbers,
)
report = analyze_topological_gaps(observed, target)
plan = build_gap_resolution_plan(report)  # plans only; executes nothing
```

Optional evidence_refs, contradictory_evidence_refs, uncertainty and
dependency_impact mappings are keyed by stable gap ID. Numeric inputs must
be in [0, 1].

`simplicial_betti_numbers` requires a face-closed finite abstract simplicial
complex. It computes ordinary homology over GF(2), not persistent homology.
It does not implement manifold geometry, curvature, category theory, causal
discovery, or general higher-dimensional geometric inference.

## Boundaries

TIC never changes claim states, accepts hypotheses, establishes causality,
authenticates evidence, validates experimental truth, runs laboratory
experiments, or executes arbitrary code. Formal verification remains with
IMIA's existing formal verification subsystem and review policy.

## Not yet implemented

Persistent homology, calibrated domain-specific scoring, source authentication,
cross-domain semantic mappings, causal inference, autonomous research execution,
and physical laboratory integration remain future work.
