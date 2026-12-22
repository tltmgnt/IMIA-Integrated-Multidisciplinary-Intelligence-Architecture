# Milestone 13 — Autonomous Hypothesis & Experimental Design Engine Ω

## Objective

Convert caller-supplied topology gaps into traceable competing hypotheses and
falsifiable experiment-design records. This structures the proposal stage; it
does not claim that an AI-generated proposal is a scientific result.

## Pipeline

1. Accept a structured TGA topology report.
2. Assign deterministic identifiers to each missing node and edge.
3. Generate an alternative hypothesis and a null hypothesis for each gap.
4. Create a presence/absence discrimination design template.
5. Copy predictions and protocol details only from explicit, gap-keyed input.
6. Report missing protocol fields and mark incomplete designs accordingly.
7. Hand reviewed plans to independent researchers for preregistration and execution.
8. Route actual results and evidence through the Milestone 11 quality gate and
   Milestone 12 scheduled assurance integration.

## Protocol contract

The protocol_by_gap mapping is keyed by generated gap IDs (NODE-1, EDGE-1, ...).
Each supplied protocol must include:
- measurement
- positive_prediction
- null_prediction
- falsification_criterion
- control
- sample_size_rationale
- preregistered: true

READY_FOR_EXPERT_REVIEW means only that these fields are present. It does not
certify statistical power, methodological validity, safety, ethics approval,
causal identification, or domain feasibility.

## Output and epistemic boundaries

The output schema is imia.hypothesis-experiment-plan/1.0. Every plan records
its source gap, competing hypotheses, protocol fields, missing fields, and
execution_status=NOT_EXECUTED.

The engine does not call a language model, fabricate empirical predictions,
run computational or laboratory experiments, create evidence, or mark a claim
SUPPORTED. It does not replace preregistration, ethics review, independent
replication, adversarial testing, or external governance authority.

## Validation

Run pytest tests/test_hypothesis_experiment_engine.py and then pytest.
Tests cover competing-hypothesis generation, protocol completeness, explicit
non-acceptance, malformed inputs, and deterministic limits.
