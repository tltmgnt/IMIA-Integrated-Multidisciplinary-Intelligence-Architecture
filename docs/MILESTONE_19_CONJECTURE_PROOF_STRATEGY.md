# Milestone 19 — Conjecture Testing & Proof Strategy Engine Ω

## Objective

Create a structured research-planning layer that screens candidate lemmas against
explicit finite-domain assumptions, records bounded counterexample outcomes, and
emits unproved proof-strategy templates for expert formalization.

## Workflow

1. Accept an explicitly encoded conjecture and finite integer domain.
2. Accept candidate lemma propositions and optional strategy hints.
3. Run each candidate through the Milestone 18 bounded counterexample engine.
4. Classify each candidate as REFUTED_WITHIN_DECLARED_DOMAIN,
   SURVIVES_BOUNDED_SEARCH, or SEARCH_INCOMPLETE.
5. Emit a Lean-style theorem template with an explicit `sorry` placeholder.
6. Preserve a digest-bound plan and governance limitations.

## Interpretation

A candidate that survives bounded screening is not proved. A candidate lemma is
not automatically implied by the main conjecture, and this milestone does not
establish that the lemma is sufficient to prove the conjecture. The generated
Lean-style template is not a verified theorem and deliberately contains `sorry`.

## Supported scope

The screening domain is finite integer variables with linear assumptions and
linear claims supported by Milestone 18. Strategy hints are planning metadata:
DIRECT, INDUCTION, CONTRADICTION, CASES, and INEQUALITY. They do not cause a
proof assistant to execute a tactic.

## Governance

No theorem is marked proved; no proof checker is invoked; no TECT-X state
transition is authorized. Scientific acceptance remains NOT_EVALUATED.

## Validation

Run `pytest tests/test_conjecture_strategy.py` and the full repository suite.
Tests cover bounded survivors, refuted candidates, budget exhaustion, malformed
lemmas, duplicate identifiers, unsupported hints, and explicit unproved status.
Tests are authored; CI must execute them before merge.
