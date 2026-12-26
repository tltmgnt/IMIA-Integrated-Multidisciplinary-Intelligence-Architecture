# Independent statement-review receipt protocol

## Purpose

This protocol turns a completed independent statement review into a version-bound, integrity-checkable record. It is deliberately separate from proof review, proof reproduction, and formal theorem verification.

## Required bindings

Every receipt must bind together:

1. One of the six campaign IDs.
2. The official CMI PDF URL and the SHA-256 of the exact ingested PDF bytes.
3. The exact Git commit containing the transcription reviewed.
4. Reviewer name, affiliation, relevant expertise, conflict declaration, and independence declarations.
5. A line-by-line comparison and explicit decisions on quantifiers, hypotheses, domain/normalization, and alternatives/exclusions.
6. An explicit ACCEPT or REQUEST_CORRECTION decision.
7. A preserved signed review artifact, its SHA-256, UTC signing time, and a description of how the reviewer's identity/signature was verified.

The machine-readable contract is `review-receipt.schema.json`. The six-campaign ledger starts in PENDING and must not be pre-populated with invented reviewers, signatures, hashes, or outcomes.

## Acceptance rules

- ACCEPT is valid only when every fidelity checklist item is true and the corrections list is empty.
- REQUEST_CORRECTION is not an accepted review. Correct the transcription in a new commit, retain the earlier receipt, and request a new review against the new commit.
- A reviewer must be independent of both the transcription author and the first-pass auditor.
- A repository maintainer checks completeness, hashes, campaign binding, and independence metadata. This administrative check does not replace the reviewer's mathematical comparison.
- Never overwrite a signed receipt. Corrections and superseding reviews are new immutable artifacts.

## State machine

`PENDING -> ACCEPTED` only after a complete ACCEPT receipt is retained and its referenced PDF, transcription commit, and signed evidence artifact are verified.

`PENDING -> CORRECTION_REQUIRED` when a valid REQUEST_CORRECTION receipt is retained.

`CORRECTION_REQUIRED -> PENDING` only after a corrected transcription is committed and a new review is requested. The prior receipt remains in the audit trail.

## Assurance boundary

This gate establishes documented review provenance and integrity of review artifacts. It does not establish that the mathematical statement is true, that a proposed proof is valid, or that any Millennium Problem is solved. No reviewer or review outcome is asserted by the initial ledger.
