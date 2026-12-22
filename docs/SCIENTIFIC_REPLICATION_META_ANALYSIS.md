# IMIA Milestone 24 — Scientific Replication & Meta-Analysis Ω

## Purpose
Synthesize comparable study-level effect estimates and diagnose consistency across independent research campaigns.

## Inputs
Each study supplies a unique study ID, cohort ID, dataset digest, effect estimate, and standard error. The analysis plan and expected direction are preregistered. Cohort and dataset identifiers are caller-provided duplicate/overlap screens, not independently authenticated.

## Methods
- Inverse-variance fixed-effect synthesis.
- DerSimonian-Laird random-effects synthesis.
- Cochran's Q, degrees of freedom, I-squared, and between-study variance.
- Per-study normal-approximation intervals and direction.
- Directional concordance against the preregistered expectation.
- Leave-one-study-out pooled estimates and influence shifts.
- Append-only SQLite report ledger with SHA-256 hash chaining.

## Interpretation
A pooled interval excluding zero is not itself proof of a robust discovery. Directional concordance is not full replication: protocols, populations, measurement systems, and bias structures may differ. Heterogeneity statistics describe dispersion but do not explain it.

## Limitations
The engine accepts study-level effect estimates and standard errors rather than raw participant data. It does not recalculate study effects, authenticate source datasets, detect all overlapping cohorts, model moderators, correct publication bias, or establish causal validity. DerSimonian-Laird and normal-approximation intervals may be poorly calibrated with few studies or high heterogeneity.

## Governance boundary
Reports are evidence-analysis artifacts only. They do not automatically update evidence weights, alter claim states, or assert scientific resolution. Hash chaining is tamper-evident, not tamper-proof.
