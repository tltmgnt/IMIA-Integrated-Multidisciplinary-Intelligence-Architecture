# Six-Problem Millennium Review Registry

## Purpose

`imia.millennium_review_registry` creates one auditable review record for each of the six Clay Millennium Prize Problems. It joins the dated CMI status snapshot with claim-intake records already present in IMIA and provides a common place to attach source-reviewed scope transcriptions.

## Current behavior

The registry covers:
- Riemann Hypothesis
- Navier–Stokes existence and smoothness
- Yang–Mills existence and mass gap
- Hodge conjecture
- Birch–Swinnerton-Dyer conjecture
- P versus NP

Where the claim-intake module has a public announcement record, the registry links that claim ID. It does not invent claim records for the other problems.

## Scope transcription policy

Every record has three independent scope slots:
1. official Clay statement;
2. manuscript theorem;
3. Lean declaration.

Each slot uses the comparator's required fields: domain, hypotheses, quantifiers, conclusion, initial conditions, boundary conditions, forcing conditions, and regularity assumptions.

The default registry deliberately leaves all three sources untranscribed. This yields `INCOMPLETE`, not a guessed match. Researcher-supplied inputs are labelled `RESEARCHER_SUPPLIED_UNVERIFIED`; the registry does not authenticate the source or certify the transcription.

## APIs

- `build_millennium_review_registry(scope_inputs=None)`: full six-problem registry.
- `millennium_review_report(scope_inputs=None)`: compact per-problem report of mismatches and missing fields.
- `validate_millennium_review_registry(registry)`: checks six-problem coverage and non-promotion invariants.

For supplied inputs, `scope_inputs` maps a stable problem ID to exactly three mappings: `official`, `manuscript`, and `lean`. Each mapping uses the comparator's exact field vocabulary.

## Baseline report interpretation

With no source transcriptions, all six problems are `INCOMPLETE`. Each has 24 missing source-field entries (8 fields × 3 sources). The existing intake snapshot links three public claim records (Riemann, Navier–Stokes, BSD); the remaining three have no announcement intake record in this snapshot.

This is a work inventory, not a statement that all six problems are unsolved or that any announcement is accepted.

## Safeguards

Every record retains `solution_claim=false`. Semantic equivalence, proof validity, and Millennium resolution remain `NOT_ASSESSED`. A later reviewer must cite the exact Clay statement, manuscript version, Lean declaration, imported axioms/dependencies, and independent review before drawing mathematical conclusions.
