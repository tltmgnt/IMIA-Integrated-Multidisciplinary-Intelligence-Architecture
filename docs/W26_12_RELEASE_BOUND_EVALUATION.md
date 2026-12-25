# W26.12 — Release-bound empirical policy evaluation

**Implementation:** W26.12 evaluator foundation.  
**Validation:** CI pending on this increment; no empirical benchmark result is claimed.

## Purpose

Bind a held-out active-learning evaluation to a verified W26.11 frozen release. The evaluator verifies exact artifact bytes before parsing inputs, constructs typed experiment candidates from the frozen candidate bundle, runs the existing W26.8 comparison, and summarizes paired deltas with W26.9 uncertainty utilities.

## Artifact JSON contracts

- `train_data`: `{"case_ids": ["train-001"]}`
- `validation_data`: `{"case_ids": ["validation-001"]}`
- `test_data`: `{"held_out_cases": [...]}`
- `candidate`: schema `imia.w26-12-candidate-bundle.v1`, a stable `candidate_id`, and `evaluation_engine: imia.w26_8.active_learning.v1`
- `baseline_bundle`: `{"baselines": {"baseline-name": "experiment-id"}}`
- `preregistered_protocol`: non-empty `protocol_id`
- `analysis_plan`: optional `cost_weight`, `risk_weight`, `max_cost`, `max_risk`, `bootstrap_resamples`, `bootstrap_seed`, and `confidence_level`.

Test cases carry `case_id`, optional `stratum`, normalized `priors`, candidate records (experiment ID, likelihoods, optional cost/risk/feasible), and observed outcome labels for every candidate.

## API

```python
from imia.w26_12_release_evaluation import evaluate_verified_benchmark_release

report = evaluate_verified_benchmark_release(
    manifest=frozen_manifest,
    artifact_bytes=retained_artifact_bytes,
)
```

The output binds release ID/version, manifest digest, candidate/protocol IDs, role digests, evaluation summaries, paired uncertainty, and a canonical result digest. The evaluator does not execute candidate code; it evaluates the declared candidate model using the installed W26.8 engine.

## Fail-closed behavior

- Rejects any W26.11 manifest or byte-integrity failure before parsing.
- Rejects malformed JSON and duplicate JSON object keys.
- Requires train/validation disjointness and delegates train/test overlap checks to W26.8.
- Requires frozen candidate and baseline declarations.
- Rejects unsupported analysis-plan fields.
- Reports paired uncertainty unavailable when fewer than two held-out cases exist.

## Limitations

A valid manifest proves byte identity relative to supplied bytes only. The evaluator does not authenticate sources, prove independence or representativeness, verify split semantics beyond train/validation IDs and W26.8 train/test ID overlap, enforce held-out access controls, prove preregistration timing, run arbitrary candidate implementations, or validate measurements. The bootstrap/sign test inherit their sampling assumptions. Test fixtures are not independent benchmark observations. No empirical superiority or scientific-truth claim is made.

**Next action:** construct a real release from independently sourced, licensed data; obtain independent review of provenance, split/leakage controls, preregistration and baseline fairness; then reproduce the evaluation from retained artifacts.
