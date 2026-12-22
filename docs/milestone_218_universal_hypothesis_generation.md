# IMIA Milestone 218 — Universal Hypothesis Generation & Research Opportunity Engine

## Purpose

Milestone 218 converts explicitly registered scientific gaps and cross-disciplinary
connections into structured, ranked candidate research hypotheses. It is a synthesis
and governance layer, not an autonomous scientific-discovery claim.

## Inputs

- Validated Milestone 216 scientific gap records.
- Validated Milestone 217 cross-disciplinary connection records.
- Proposed mechanisms and explicit transfer assumptions.
- Predicted observations and rejection conditions.
- Failed and inconclusive research references.
- Counterexample references and competing explanations.
- Evidence deficiencies and a transparent six-dimension review-priority rubric.

Cross-domain opportunities must cite a registered cross-disciplinary connection whose
endpoints are included in the opportunity's source gap set.

## Outputs

Each candidate contains:
- A conditional hypothesis statement and proposed mechanism.
- Source domains, disciplines, gaps, and connection identifiers.
- Explicit assumptions and predicted observations.
- Rejection conditions and a proposed experiment.
- Evidence deficiencies, failed/inconclusive work, counterexamples, and alternatives.
- A deterministic SHA-256 digest and a weighted review-priority score.

## Priority model

| Dimension | Weight |
|---|---:|
| Significance | 25% |
| Falsifiability | 20% |
| Evidence readiness | 15% |
| Cross-domain leverage | 15% |
| Tractability | 15% |
| Uncertainty reduction | 10% |

Each input is an integer from 0 through 5. The result is normalized to 0–100.
The score orders candidates for review; it is not a probability, truth score, novelty
measure, expected impact, or proof assessment.

## Governance

All generated records remain in CANDIDATE state. Human review and preregistration are
required before an experiment may be scheduled. This module does not authenticate
reviewers, perform preregistration, execute experiments, retrieve literature, or
validate empirical observations. It preserves evidence references supplied by callers;
it does not independently verify the referenced evidence.

The engine does not use an LLM or external knowledge source to invent missing
scientific content. Hypothesis wording is assembled from explicitly supplied inputs.
Missing assumptions, predictions, rejection conditions, or competing explanations
cause validation to fail.

## Validation boundaries

- 20 synthetic unit tests are authored; their execution status must be checked separately.
- No experiment, simulation, literature review, or independent reproduction is claimed.
- No scientific discovery, novelty, causal relationship, or proof is asserted.
- Proof validity remains NOT_VERIFIED.
- The scoring model is a review-priority heuristic and requires domain-specific calibration.

## Files

- `src/imia/universal_hypothesis_generation_218.py`
- `tests/test_universal_hypothesis_generation_218.py`
- `docs/milestone_218_universal_hypothesis_generation.md`
