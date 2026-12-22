# Research Outcome and Mathematical Discovery Assessment

## Purpose

Milestone 162 adds a deterministic, read-only classification layer for mathematical research artifacts. It distinguishes candidate conjectures, lemma candidates, counterexamples, computational discoveries, formal results, and independently validated contributions.

## Evidence binding

Every record binds an outcome ID to a problem, exact statement ID/version and SHA-256, source SHA-256, and candidate ID. Computational discoveries require a result digest. Formal-result classifications require references to a certificate, authenticated attestation, independent replay, and proof-integrity report. Independently validated contributions additionally require independent-review and reproduction report digests.

These are references to evidence records, not claims that this module has independently rerun or validated them. Upstream validators remain responsible for authenticating signatures, replaying evidence, and checking exact proof bindings.

## Novelty

Novelty labels are limited to a declared corpus digest and explicit search-coverage description. `POTENTIALLY_NOVEL` is not a guarantee of priority or originality. Without a corpus and search coverage, the only valid classification is `NOVELTY_UNASSESSED`.

## Safety invariants

The report is read-only. It always preserves:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

Even a `FORMAL_RESULT` or `INDEPENDENTLY_VALIDATED_CONTRIBUTION` record is an evidence classification for subsequent audit/review, not an assertion that a theorem is proved or a Millennium Problem is solved.

## Limitations

All submitted metadata and digests are caller-supplied. This module does not establish source authority, authenticate mathematical identities, inspect proof terms, execute Lean, independently reproduce computation, search all mathematical literature, or determine mathematical truth.
