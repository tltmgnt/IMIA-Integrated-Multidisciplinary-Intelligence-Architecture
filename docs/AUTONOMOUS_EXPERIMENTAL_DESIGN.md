# IMIA Milestone 37 — Autonomous Experimental Design & Optimal Scientific Intervention Ω

## Purpose

M37 converts an explicitly unverified M36 causal hypothesis into a reviewable
experimental-design proposal. It does not establish causality, authorize an
intervention, recruit participants, execute an experiment, or accept scientific
claims.

## Pipeline

1. Validate the M36 report schema and bind its report ID and SHA-256 digest.
2. Admit only proposed or unverified hypotheses.
3. Validate candidate designs: arms, control/treatment roles, outcomes,
   duration, design type, intervention restrictions, and declared budget.
4. Calculate sample-size plans only when users supply the assumptions.
5. Calculate model-based expected information gain only when users supply
   scenario probabilities and normalized posterior distributions.
6. Preserve objectives and eligible designs without inventing a composite
   score, automatic winner, or unreviewed intervention.
7. Emit a reproducibility checklist and explicit not-executed governance state.
8. Store the report in an append-only, hash-linked SQLite ledger.

## Statistical methods

### Two-arm sample size

For independent means under a normal approximation, the engine computes:

n_t = ceil((z_(1-alpha/2) + z_power)^2 * sigma^2 * (1 + 1/r) / delta^2)

where r = n_control / n_treatment. The control sample is rounded up to
ceil(r * n_t). The report records all supplied inputs and limitations.
No adjustment is made for clustering, repeated measures, multiplicity,
attrition, finite populations, or non-normal outcomes.

### Expected information gain

For supplied scenario probabilities p(s) and posterior hypothesis
distributions P(H|s), the engine computes:

EIG = sum_s p(s) KL(P(H|s) || P(H))

where P(H) is the probability-weighted posterior mixture. The value is
conditional on the supplied model and expressed in nats. It is not measured
information, empirical evidence, or a guarantee of experimental utility.

## Output and governance

- Report schema: imia.autonomous-experimental-design/1.0
- Execution state: PROPOSED_NOT_EXECUTED
- No automatic design selection or ranking.
- No simulated result can be accepted as an observation.
- Human domain/statistical review, ethics/safety review, preregistration,
  instrument calibration, data dictionary, analysis plan, and deviation log
  are required before execution.
- A design proposal does not authorize or perform an intervention.
- Causal claims and hypothesis updates remain unaccepted pending actual
  observations, design-compliance review, appropriate analysis, and
  independent reproduction.

## Files

- src/imia/autonomous_experimental_design.py
- tests/test_autonomous_experimental_design.py
- docs/AUTONOMOUS_EXPERIMENTAL_DESIGN.md

## Validation

The test suite contains 20 unit tests. They are authored for repository CI;
their execution status must be read from the GitHub Actions result for the
M37 pull-request head. No test pass is claimed by this document.
