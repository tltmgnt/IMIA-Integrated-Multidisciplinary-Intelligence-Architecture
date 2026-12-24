# WMC-03: Causal intervention and identification benchmark

## Purpose

WMC-03 adds an explicit causal-trial evaluation contract. It separates:
1. observational association,
2. randomized intervention estimates,
3. adjustment under declared confounder strata, and
4. counterfactual prediction scoring against synthetic ground truth.

The evaluator is a benchmark and estimation utility. It is **not** a learned causal
world model, and successful execution is not evidence that an agent has discovered
causal structure.

## API

`imia.wmc_causal.evaluate_wmc03_trial(records, assignment_design=...)`

Each record requires a unique `unit_id`, binary `treatment`, and finite observed
`outcome`.

### Randomized design

Set `assignment_design="randomized"` and provide a per-unit
`assignment_probability` strictly between zero and one. The evaluator reports a
Horvitz-Thompson average treatment effect (ATE) estimate using the supplied
probabilities, plus the unadjusted difference in means. The randomization process
and probability values are declarations supplied by the caller; this code does not
authenticate them.

### Observational design

Set `assignment_design="observational"` and provide
`confounder_stratum` for every unit. The evaluator reports a standardized
within-stratum difference. It fails closed if any represented stratum lacks either
treatment arm. This controls only the declared strata; it does not prove that all
confounding has been measured.

### Synthetic counterfactual benchmark

Synthetic records may additionally provide both `potential_outcome_0` and
`potential_outcome_1`. The observed outcome must match the potential outcome
under the assigned treatment (consistency). Optional predicted potential outcomes
are scored with potential-outcome MAE and individual-treatment-effect MAE.

Both potential outcomes are available only because a simulator supplies an oracle.
In ordinary real-world trials, only one potential outcome is observed per unit.
Do not report oracle counterfactual metrics as real-world evidence.

## Identification assumptions and limitations

- Consistency and a well-defined intervention.
- No interference between units (part of SUTVA).
- Positivity / overlap.
- Random assignment and correct assignment probabilities for the randomized estimator.
- Conditional exchangeability within supplied strata for the observational estimator.
- Correctly specified and sufficiently complete confounder strata for observational adjustment.

The evaluator does not compute confidence intervals, authenticate randomization,
validate source provenance, establish external validity, or prove causal mechanisms.
The Horvitz-Thompson estimate can be noisy in small samples or with extreme propensities.
Use preregistered designs, uncertainty quantification, sensitivity analysis, and
independent replication before scientific acceptance.

## ResearchOS assurance boundary

The result records assumptions, design, diagnostics, estimator, and the
`NOT_SUBMITTED` status. It deliberately sets `scientific_claim=false`. Hashing,
if added by a downstream evidence pipeline, would establish byte integrity only;
it would not authenticate trial custody or prove assumptions.

## Acceptance tests

- Recover a known finite-sample ATE in a deterministic randomized fixture.
- Recover a within-stratum effect under observational confounding.
- Reject missing overlap, duplicate units, inconsistent potential outcomes, and
  counterfactual scoring without a synthetic oracle.
- Keep scientific acceptance and ResearchOS submission closed.
