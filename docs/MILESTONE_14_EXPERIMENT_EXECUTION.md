# Milestone 14 — Autonomous Experiment Execution & Reproducibility Engine Ω

## Scope

This milestone executes only bounded integer optimization problems supported by
`imia.workflow.run_problem`. It is a computational execution demonstrator, not
a general-purpose sandbox, laboratory controller, causal inference engine, or
autonomous scientific discovery claim.

## Execution lifecycle

1. Accept a Milestone 13 plan marked READY_FOR_EXPERT_REVIEW, preregistered,
   and NOT_EXECUTED.
2. Accept a problem encoded in the existing bounded integer workflow schema.
3. Optionally accept an explicit preregistered expectation containing one or
   more of candidate_status, objective_value, and assignment.
4. Execute the bounded workflow and preserve the experiment record.
5. Replay the retained experiment using the existing deterministic replay API.
6. Compare observed fields against the supplied expectation without changing it.
7. Emit an integrity-digested execution package and a review-required evidence
   candidate.

## Outcomes

- PREDICTION_MATCH: every supplied comparison field matches.
- PREDICTION_MISMATCH: at least one supplied field differs.
- NOT_COMPARED: no expectation was supplied.
- REPLAY_FAILED: retained result could not be independently reproduced.

A mismatch is an informative result, not a software error or proof that a
scientific hypothesis is false. The caller is responsible for preserving the
expectation before execution; the package cannot independently establish
preregistration time or authorship.

## Assurance boundary

Execution records and deterministic replay support reproducibility. They do not
by themselves establish that a model represents reality, that an experiment
is externally valid, or that a claim is scientifically supported. The emitted
evidence_candidate is deliberately marked traceable=false pending provenance
and independent review. Scientific acceptance remains NOT_EVALUATED and must
pass the Milestone 11 evidence gate and Milestone 12 assurance process.

## Validation

Run:
```bash
pytest tests/test_experiment_execution.py tests/test_experiment_replay.py
pytest
```
The tests cover bounded execution, replay, prediction comparison, rejection of
incomplete plans, invalid expectations, integrity tampering, and non-acceptance.
