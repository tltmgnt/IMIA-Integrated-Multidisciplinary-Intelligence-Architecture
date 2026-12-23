# IMIA M46 — Autonomous Scientific Evidence Synthesis & Cross-Experiment Meta-Analysis Ω

## Purpose
M46 creates a provenance-preserving descriptive synthesis across multiple M44 experiments and M45 replication records. It identifies repeated outcomes, differing outcomes, evidence-status mixtures, declared deviations, and links to any M45 human adjudication records.

## Inclusion rules
- At least two distinct experiment IDs.
- Each study must provide its M44 experiment and outcome, its M45 engine, and one or more M45 replication IDs.
- Each outcome must bind the exact experiment digest.
- Each replication must bind the exact experiment and outcome digests.
- All included experiments must have exactly matching observable and declared conditions. The engine does not silently pool unlike experimental settings.
- Optional M45 proposal/adjudication references are validated against their source digests.

## Outputs
- Immutable experiment/outcome/replication provenance references.
- Descriptive counts by exact observed-outcome string.
- Counts of VERIFIED, UNVERIFIED, and DISPUTED labels.
- Declared deviation totals.
- Per-experiment clean replication agreement/disagreement counts.
- Cross-experiment consistency classifications, including disputed evidence and outcome heterogeneity.

## Important scope limitation
Despite the milestone name, this version is **not a statistical meta-analysis**. It does not calculate effect sizes, confidence intervals, inverse-variance weights, pooled estimates, statistical significance, or causal effects. It is a descriptive evidence-synthesis layer that makes heterogeneity and provenance visible. Statistical pooling requires compatible quantitative endpoints, prespecified estimands, variance data, study design checks, and a separately validated statistical module.

Repeated agreement is not proof. Evidence statuses and external records are caller-supplied and not independently authenticated. No theory, claim, or TECT-X state is automatically promoted, rejected, revised, or mutated.

## API
- `synthesize(studies=..., synthesis_id=..., question=..., synthesis_method=..., inclusion_rationale=..., exclusions=..., analyst=..., synthesized_at=...)`
- `get_synthesis(synthesis_id)`
- `verify_event_ledger()`

Each study object contains `m44_engine`, `experiment_id`, `outcome_id`, `m45_engine`, `replication_ids`, and optionally `proposal_id` and `adjudication_id`.

Run:
```bash
PYTHONPATH=src pytest -q tests/test_autonomous_cross_experiment_evidence_synthesis.py
```
