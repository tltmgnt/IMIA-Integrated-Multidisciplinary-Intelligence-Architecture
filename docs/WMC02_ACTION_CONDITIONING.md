# WMC-02: Action-conditioned prediction

## Objective

Determine whether a model's next-state predictions improve when supplied with
the observed action, compared with two predictive controls:
1. a zero-action prediction; and
2. a shuffled-action prediction generated with a declared permutation method
   and seed.

## Evaluator

The imia.action_conditioning.evaluate_action_conditioning_trial function
evaluates the three caller-supplied predictions against the same observed
next-state feature map and the same declared tolerances and weights. It reports
MAE, improvement over each control, and whether the action-conditioned
prediction beats each control. Aggregation preserves every trial and reports
descriptive means and population standard deviations for one model version and
one held-out split.

The evaluator records a shuffle method and permutation seed, but cannot verify
that the caller actually permuted actions correctly. A benchmark harness should
retain the action arrays, permutation indices, code revision, and dataset digest
so reviewers can reconstruct the control.

## Protocol

- Freeze validation/test/OOD partitions before tuning.
- Evaluate each model across multiple independently initialized training seeds.
- Use a distinct, recorded permutation seed for each shuffled-action control.
- Keep the observed action, zero-action, and shuffled-action predictions paired
  with the same held-out observation/outcome.
- Report test and OOD results separately; retain every trial and failure.
- Preregister feature units, tolerances, weights, action-shuffle procedure, and
  the primary metric before inspecting test outcomes.
- Include persistence and other task-appropriate baselines where meaningful.

## Interpretation boundary

If action-conditioned predictions outperform both controls, the result supports
the narrow claim that action inputs improve predictive performance on the
evaluated held-out data under the declared protocol. It does not show that the
model has identified causal effects, that the shuffled control is valid, or
that a real-world intervention would produce the predicted outcome.

Causal claims belong to WMC-03 and require a separate intervention design,
identification assumptions, negative controls, diagnostics, and sensitivity
analysis. Predictive ablation is not causal identification.
