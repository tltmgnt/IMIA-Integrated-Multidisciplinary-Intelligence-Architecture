# IMIA Milestone 16 — Autonomous Scientific Discrepancy & Failure Analysis Ω

## Purpose

Convert a reproduction mismatch or inconclusive execution into a structured,
evidence-linked discrepancy dossier. The module classifies differences in
code, dataset, execution environment, output, methodology, and measurement.
It proposes discriminating diagnostic experiments and emits a temporal
revalidation signal for the affected claim.

## Workflow

1. Bind the dossier to the preregistered manifest digest, experiment, and claim.
2. Compare observed run digests with expected manifest digests.
3. Add methodology and measurement review observations only when supplied
   with descriptions and evidence references.
4. Generate competing diagnostic hypotheses with explicit discriminating tests.
5. Emit a revalidation recommendation without automatically changing claim state.

## Dispositions

- `NO_RECORDED_DISCREPANCY`: reproduced output and no recorded mismatch.
- `DISCREPANCY_REQUIRES_DIAGNOSIS`: one or more differences were classified.
- `INSUFFICIENT_EXECUTION_EVIDENCE`: execution was inconclusive.
- `FAILURE_UNCLASSIFIED`: failed run without a classifiable mismatch.

## Epistemic and engineering boundaries

The engine performs deterministic comparison and rule-based classification.
It does not discover the true cause, rank causal likelihood, execute diagnostic
experiments, or invalidate a prior scientific claim. Hypotheses are unranked
until controlled evidence discriminates among them. The module does not
currently write into `TemporalRegistry`; the dossier's revalidation object is
an integration-ready signal for a separately authorized workflow.

A reproduction runner must independently attest that it used the declared
code, dataset, and environment. A matching digest is not proof of execution.
Methodology and measurement classifications require explicit, provenance-
bearing observations; absent data is not silently inferred.

## Validation

Eight focused pytest cases cover digest mismatch dimensions, methodology and
measurement observations, inconclusive runs, successful reproduction, binding
validation, and epistemic limits. These tests must run in the repository CI
before the milestone is considered validated.
