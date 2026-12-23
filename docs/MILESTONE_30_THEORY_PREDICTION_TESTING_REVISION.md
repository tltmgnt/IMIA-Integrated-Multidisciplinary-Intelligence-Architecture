# Milestone 30 — Autonomous Mathematical Theory Prediction, Testing & Revision Ω

## Objective
Close the candidate-theory loop with discriminating-case generation, evaluation against supplied observations, and explicit revision proposals.

## Pipeline
1. Verify the Milestone 29 synthesis digest.
2. Generate discriminating cases from supplied assignments where candidate theories predict different outcomes.
3. Evaluate candidate relations against supplied observations.
4. Identify mismatching candidate IDs and preserve the exact observation provenance.
5. Attach caller-supplied revision candidates as proposals only; never silently replace a theory.
6. Hash the evaluation artifact and preserve its source synthesis digest.

## Assurance boundary
A prediction is not verification. A match is evidence only on the supplied observation. A mismatch challenges the encoded relation on that case; it does not automatically reject a broader mathematical claim. Revision proposals are not applied automatically. No formal kernel is run by this module, and no theorem or TECT-X state is promoted.

## Validation
`pytest tests/test_mathematical_theory_evaluation.py tests/test_mathematical_theory.py`
