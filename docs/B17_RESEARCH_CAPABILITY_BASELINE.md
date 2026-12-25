# B17 — End-to-End Research Capability Baseline

## Purpose

B17 establishes a measurable baseline for the mathematical research lifecycle. It
does not add another orchestrator. It evaluates explicit stage records from the
existing IMIA components and makes missing execution and evidence visible.

## Stage coverage

1. Problem intake
2. Mathematical representation
3. TGA-Ω gap analysis
4. Method planning
5. Hypothesis generation
6. Experiment design
7. Experiment execution
8. Result analysis
9. Counterexample search
10. Formal verification
11. Independent reproduction
12. Assurance review
13. Research dossier

A missing stage is reported as NOT_RUN; it is never silently treated as passed.
A passed stage must cite at least one evidence artifact whose declared source commit
matches the baseline commit. Evidence references and hashes are integrity metadata,
not authentication.

## Metrics

- coverage_ratio: fraction of declared stages with an explicit stage record.
- execution_completion_ratio: fraction of all stages explicitly marked passed.
- stage_counts: passed, failed, blocked, and not-run counts.
- evidence_counts: count by declared evidence kind.
- validation_errors: schema/record consistency issues.

There is intentionally no composite intelligence score. A completion ratio is a
workflow-coverage measure, not a measure of mathematical correctness.

## Evidence distinctions

- SOFTWARE_TEST: software behavior checked by tests.
- COMPUTATIONAL_RESULT: output of a computational method.
- FORMAL_PROOF_ARTIFACT: externally produced proof artifact; it still requires
  a validated formal toolchain and exact theorem/statement binding.
- INDEPENDENT_COMPUTATIONAL_REPRODUCTION: a distinct computational reproduction.
- EMPIRICAL_REPLICATION: an independent empirical experiment.
- HUMAN_REVIEW: a declared human review record.
- PROVENANCE_ATTESTATION: a cryptographic provenance record.

These evidence kinds are not interchangeable. Passing every workflow stage yields
BASELINE_WORKFLOW_COMPLETE, while scientific_acceptance remains NOT_ESTABLISHED.
The evaluator does not authenticate evidence producers, execute proof checkers,
replay experiments, or establish theorem truth.

## Existing architecture reused

The baseline is designed to assess the existing research planner, open-ended research
orchestrator, experiment execution, TGA-Ω, world-model challenge, campaign assurance,
and B11–B16 mathematical assurance components. It intentionally does not duplicate
their execution logic.

## Validation

The focused test suite covers empty/incomplete baselines, evidence requirements,
duplicate stage/evidence identifiers, stale commit references, malformed digests,
invalid evidence kinds, missing failure reasons, complete workflow coverage, and
report fingerprint mutation. Tests validate the evaluator's software behavior only.
