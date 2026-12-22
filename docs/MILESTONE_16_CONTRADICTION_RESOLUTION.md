# Milestone 16 — Autonomous Scientific Contradiction Resolution & Theory Competition Engine Ω

## Objective

Turn contradiction candidates from Milestone 15 into a structured diagnostic
workflow. The engine enumerates competing explanations, records reviewer-supplied
diagnostic signals, and proposes tests that can discriminate among explanations.

## Diagnostic classes

1. Data or provenance error
2. Model or encoding error
3. Execution or environment error
4. Measurement or observation error
5. Genuine theoretical disagreement

All five remain open alternatives unless a reviewer supplies a recognized signal.
A signal is not proof and does not close other explanations. The module never
selects a winning theory or infers a root cause.

## Theory competition

A theory competition remains NOT_RUN until there are at least two explicit
competing hypotheses, distinct prospective predictions, a preregistered
discriminating experiment, independent reproduction, and adversarial review.
This milestone emits the required workflow, not experimental results.

## Governance

- Every case remains UNRESOLVED.
- No automatic transition to SUPPORTED, REJECTED, or REPRODUCED.
- Scientific acceptance remains NOT_EVALUATED.
- Human review is required before any TECT-X lifecycle decision.
- Diagnostic observations are reviewer-supplied assertions; this module does
  not authenticate the reviewer or source records.

## Validation

Run `pytest tests/test_contradiction_resolution.py` and the full test suite.
Tests cover open competing alternatives, explicit signal handling, invalid signal
rejection, malformed candidate rejection, and empty input. Tests are authored;
CI must execute them before merge.
