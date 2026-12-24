# WMC-03: randomized intervention benchmark

## Purpose

WMC-03 is distinct from next-state prediction and action ablation. It evaluates
a preregistered intervention protocol and estimates an intention-to-treat (ITT)
difference in means using randomized assignment.

## Executable boundary

`imia.wmc03_causal.evaluate_wmc03(protocol, records)` is a standard-library
evaluator. It does not train a causal model, discover a causal graph, infer
randomization from observed data, or identify individual counterfactuals.

Each record must include a unique unit ID, randomized assignment, treatment
received, outcome, negative-control outcome, intervention-fidelity score, and
all preregistered pre-treatment covariates.

The protocol must declare the ITT estimand, randomized assignment mechanism,
treatment/control labels, randomization unit, outcome, negative-control outcome,
covariates, and all required assumptions:

- random assignment;
- consistency / well-defined treatment;
- positivity;
- no interference between units;
- covariates measured before treatment;
- valid outcome measurement.

The evaluator rejects observational assignment, missing assumptions, duplicate
units, missing negative controls, low intervention fidelity, non-finite values,
and groups smaller than the configured minimum.

## Estimand and diagnostics

For randomized assignment (Z), outcome (Y), treatment arm (1), and control
arm (0), the reported estimate is the ITT contrast:

[
\widehat{ITT}=\overline{Y\mid Z=1}-\overline{Y\mid Z=0}.
]

It also reports group counts, adherence, mean intervention fidelity,
standardized mean differences for declared pre-treatment covariates, and a
negative-control outcome contrast.

Covariate balance and negative controls are diagnostics only. Neither proves
successful randomization nor excludes unmeasured bias. A failed balance
diagnostic or non-null negative control requires review; a null diagnostic
does not certify identification.

## Interpretation and assurance

The causal interpretation is conditional on the declared design and assumptions.
The protocol declaration is not authenticated by this evaluator. The reported
ITT is not a treatment-on-treated estimate and does not provide individual
counterfactual outcomes.

Every result remains `REQUIRES_INDEPENDENT_REVIEW`; independent reproduction
and physical/domain validation remain `NOT_PERFORMED`. The output explicitly
sets `solution_or_scientific_claim=false`. Synthetic benchmark success is not
evidence of a real-world causal mechanism.

Run:

```bash
pytest tests/test_wmc03_causal.py
```
