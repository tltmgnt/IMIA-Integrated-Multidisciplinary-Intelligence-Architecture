# B14 — Independent Mathematical Review Gate

B14 adds a claim-specific review packet and fail-closed assessment. It complements
B12's proof-obligation engine and B13's Lean/Coq attestation adapter.

## Required review evidence

A packet binds the review to the exact claim identifier, canonical statement
digest, and source commit. It records reviewer expertise and affiliation,
author/implementer separation declarations, conflict-of-interest disclosure,
review method and scope, assumptions examined, a structured mathematical
checklist, independent-check artifact, counterexample analysis, objections,
and evidence references.

Reviewers should examine statement transcription, definitions and quantifiers,
all hypotheses, logical dependencies, boundary cases, degeneracies,
singularities, limiting cases, dimensional/type consistency, admissible
transformations, counterexamples, and whether conclusions exceed the declared
domain. For formal proofs, inspect the exact theorem statement, imports,
axioms, prover, toolchain, and trusted-kernel evidence.

## Independence and conflict controls

The adapter blocks self-review and requires declarations that the reviewer is
neither author nor implementer. It requires a separate codebase and runtime for
an independent computational check. Conflicts must be assessed; disclosed
conflicts remain visible for human governance.

These are declarations, not identity verification. A production review
program must verify reviewer identity and qualifications, audit affiliations
and conflicts, retain signed reports, and inspect referenced artifacts.
Hashes are integrity fingerprints, not proof of custody.

## Dispositions

- REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE: complete packet, acceptance, and no
  unresolved objections.
- REVIEW_REJECTED: reviewer rejects the claim.
- FURTHER_TESTING_REQUIRED: additional work is required.
- BLOCKED: identity binding, independence, evidence, checklist, or
  counterexample gates are incomplete or inconsistent.

No disposition means a theorem is true. Acceptance is limited to the declared
domain, assumptions, and review scope. A no-counterexample result is limited
to the method and scope actually searched. The adapter does not execute proof
assistants, authenticate reviewers, inspect evidence artifacts, or promote
epistemic state.

## Quiver boundary

A reviewer may accept a finite rational moment-map identity within its exact
fixture/domain assumptions. That cannot be generalized to the construction,
quotient, smoothness, or global geometry of Nakajima quiver varieties without
separate statements and proofs. Keep finite computational validation, formal
kernel checking, independent reproduction, and expert mathematical review as
distinct evidence classes.

## API and validation

Use assess_independent_mathematical_review with the packet and expected claim
ID, statement digest, source commit, and author. The fingerprint detects
mutation but does not authenticate provenance. CI validates the adapter
contract, not a mathematical claim.
