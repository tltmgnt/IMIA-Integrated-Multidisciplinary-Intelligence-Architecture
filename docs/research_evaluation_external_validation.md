# Milestone 150 — Full research evaluation and external validation

## Purpose

Milestone 150 adds a problem-scoped evaluation contract for the seven Millennium Prize Problem adapters. It measures whether required research tracks and evidence categories have submitted traceable artifacts, then records external review decisions against the exact evaluation report digest.

It does not establish theorem truth, authenticate reviewers, execute Lean, or claim any open problem has been solved.

## Components

- `src/imia/research_evaluation.py`
- `tests/test_research_evaluation.py`
- `docs/research_evaluation_external_validation.md`

## Formal statement provenance

Every plan requires a `FormalStatementArtifact` containing a statement identifier, source reference, source SHA-256, statement-text SHA-256, and formalization status. `KERNEL_CHECKED` additionally requires formal-source and kernel-execution digests. These fields bind caller-supplied records; the module does not execute or authenticate a Lean kernel run. `NOT_FORMALIZED` is the honest default.

## Evaluation criteria

The plan derives a criterion for each adapter research track and each required evidence category. Each criterion can be marked `PASS`, `FAIL`, or `BLOCKED` with artifact provenance. Missing evidence blocks readiness. Failed evidence rejects the evaluation. All criteria marked PASS produces `READY_FOR_EXTERNAL_REVIEW` only.

A PASS means the submitter supplied an artifact digest, provenance reference, and method description. It is not a determination that the artifact is mathematically correct.

## External review

External review records bind reviewer decisions to the exact plan ID and evaluation report SHA-256. The policy requires two distinct reviewers and two distinct organization labels to record `EXTERNAL_REVIEW_RECORDED`; a challenge yields `CHALLENGED`, and insufficient or inconclusive reviews remain `REVIEW_INCOMPLETE`.

Reviewer IDs and organization labels are caller-supplied and unauthenticated. The module cannot establish real-world independence, reviewer qualifications, or conflicts of interest. The report explicitly retains these limitations. An external review record is not theorem acceptance.

## Safety invariants

- `proof_validity` remains `NOT_VERIFIED`.
- `claim_state_mutated` remains false.
- The problem status is copied from the canonical adapter; Poincare remains `SOLVED`.
- Plans and reports have deterministic SHA-256 integrity checks.
- No candidate, benchmark score, evidence submission, or reviewer vote upgrades an open conjecture to proved.

## Tests

`tests/test_research_evaluation.py` uses synthetic evidence records to check completeness, missing and failed evidence, provenance requirements, digest tampering, organization diversity, reviewer challenges, and solved-problem status. These tests do not validate the mathematical truth of any Millennium Problem.

Run with:

    python -m pytest tests/test_research_evaluation.py

## Remaining external validation work

This milestone records review metadata but does not contact universities, validate identities, or obtain real expert reviews. A future operational workflow must recruit qualified independent reviewers, verify identity and conflicts of interest outside this module, preserve signed review artifacts, and archive reproducible source/toolchain bundles.
