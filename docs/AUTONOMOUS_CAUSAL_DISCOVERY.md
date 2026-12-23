# IMIA Milestone 36 — Autonomous Causal Discovery & Mechanism Reconstruction Ω

## Purpose

M36 adds an auditable causal-model screening and mechanism-hypothesis layer on top of the M35 scientific knowledge graph. It accepts explicit candidate causal models and assumptions; it does not infer causality from graph adjacency, correlations, or shared ontology terms.

## API

```python
from imia.autonomous_causal_discovery import CausalDiscoveryEngine

engine = CausalDiscoveryEngine("causal-discovery.sqlite")
report = engine.analyze(
    campaign_id="campaign-001",
    graph_report=knowledge_graph_report,
    causal_model={
        "variables": [{"variable_id": "X"}, {"variable_id": "Y"}],
        "edges": [{"source": "X", "target": "Y",
                   "kind": "CAUSAL_CANDIDATE",
                   "causal_status": "UNVERIFIED", "evidence_refs": []}],
    },
    assumptions=[],
    exposure="X",
    outcome="Y",
)
assert engine.verify_ledger()["valid"]
```

## Capabilities

- Validates variable identifiers, edge endpoints, supported edge classes, and acyclicity.
- Screens potential common ancestors of exposure and outcome. This is a review cue, not a proven confounder set or adjustment-set algorithm.
- Enumerates directed candidate paths as possible mechanism pathways.
- Preserves externally supplied model diagnostics without inventing a universal model score or ranking.
- Produces a counterfactual analysis plan only. It does not compute potential outcomes or treatment effects.
- Generates falsifiable, explicitly unverified research hypotheses and proposed tests.
- Records upstream graph and causal-model SHA-256 digests in an append-only, hash-linked SQLite ledger.

## Causal and epistemic safeguards

An edge marked `CAUSAL_CANDIDATE` or `MECHANISTIC_CANDIDATE` is a user-supplied model assumption, not a discovered causal fact. An acyclic graph is structurally valid but not necessarily causally correct.

The analysis does not establish:
- temporal precedence;
- absence of unmeasured confounding;
- consistency, positivity, or no interference;
- correct functional form or measurement validity;
- mediation or mechanism;
- causal identification or transportability.

These assumptions must be explicitly assessed with domain-specific evidence. Candidate common ancestors are not automatically safe adjustment variables: colliders, mediators, selection mechanisms, and measurement processes require separate analysis.

## Model comparison

The module retains supplied diagnostics (for example, AIC, residual checks, or predictive metrics) but does not rank incomparable candidates or choose a model without a declared decision rule, comparable data, and reviewed assumptions.

## Counterfactuals

The counterfactual output is a plan specifying inputs needed for a future analysis. No numerical or qualitative counterfactual result is produced without a validated structural causal model and the necessary assumptions/data.

## Provenance and governance

Each report binds to the M35 graph report ID and digest and to a digest of the submitted causal model. Reports are append-only and SHA-256 hash-linked. The engine never promotes inferred relationships to evidence, accepts a causal claim, or declares a mechanism established.

## Validation

The 16-test suite covers DAG validation, cycles, unknown nodes, duplicate variables, common-ancestor screening, mechanism path enumeration, model comparison safeguards, counterfactual planning, assumption validation, graph provenance, unverified hypotheses, and ledger integrity.
