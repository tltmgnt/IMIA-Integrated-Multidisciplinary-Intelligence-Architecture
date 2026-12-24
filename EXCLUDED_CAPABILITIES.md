# Implementing the excluded capabilities without breaking IMIA's epistemic boundary

The exclusions are not all equivalent. Some can be implemented as bounded engineering services; others must remain explicitly outside automated acceptance.

| Excluded capability | Extension treatment | What remains unclaimed |
|---|---|---|
| General scientific reasoning | Typed hypothesis registry, domain-provided callable agents, evidence-linked task plans | General intelligence or domain competence |
| Autonomous experimentation | Reproducible simulation design generator | Physical experiment execution, safety approval, lab autonomy |
| General-purpose optimization | Exact finite-box linear and polynomial integer reference solvers; future pluggable SAT/SMT, interval, and continuous backends | Unrestricted nonlinear optimization, universal/global guarantees, or undecidable problem classes |
| Automatic scientific discovery | Candidate generation records with predictions and falsifiers | Discovery or scientific finding |
| General causal inference | DAG validation, ancestors/descendants, structural diagnostics | Causal identification from observational/interventional data |
| Automatic truth determination | No implementation; claim state machine blocks automatic acceptance | Truth, validity, or empirical confirmation |
| Autonomous scientific acceptance | No implementation; requires separate human/domain review | Automated acceptance |

## Why some exclusions stay excluded

Truth determination and scientific acceptance are not software functions that can be safely inferred from graph consistency or successful execution. Causal inference requires assumptions, identification conditions, study design, and domain scrutiny that cannot be supplied by a generic DAG utility. Physical experimentation requires safety, authorization, instrument integration, and operational controls outside a reference package.

## Promotion gates for future releases

1. Domain-specific validation suite and named accountable reviewers.
2. Independent benchmark data with documented provenance.
3. Explicit assumptions and failure modes for every inference method.
4. Independent verification implementation and adversarial tests.
5. Safety and authorization review for any real-world action.
6. Reproducibility record including code, dependencies, seeds, inputs, and environment.
7. No automatic transition from a model output to scientific acceptance.
