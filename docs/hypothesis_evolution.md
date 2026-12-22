# Hypothesis Evolution and Contradiction Resolution

## Purpose

Milestone 166 adds an evidence-linked registry for competing mathematical
hypotheses. It preserves the original hypothesis records while recording
supporting, contradicting, and neutral evidence as separate immutable records.

## Workflow

1. Register a hypothesis against a problem, candidate, exact statement version,
   statement digest, and source digest.
2. Register evidence by digest and polarity: SUPPORTS, CONTRADICTS, or NEUTRAL.
3. Reassess all hypotheses against the current statement/source binding.
4. Mark evidence stale when the current binding differs; stale evidence is
   excluded from current support/contradiction counts.
5. Preserve parent and supersession relationships. A superseded hypothesis
   remains in the registry and its history is not overwritten.
6. Emit a deterministic, digest-validated report.

## Assessment semantics

- PROPOSED: no current supporting or contradicting evidence.
- SUPPORTED: current supporting evidence and no current contradiction.
- CHALLENGED: current contradicting evidence and no current support.
- INCONCLUSIVE: both support and contradiction exist, or evidence/bindings are stale.
- SUPERSEDED: a later registered hypothesis explicitly supersedes this record.

SUPPORTED is an evidence classification, not acceptance as a mathematical
result. Conflicting evidence remains explicitly unresolved; the engine does
not choose a winner or silently discard counterexamples.

## Integrity and limitations

Records are frozen dataclasses with canonical SHA-256 digests. Registry
validation checks unique identifiers, parent ordering, candidate binding,
statement/source binding, and registry integrity. The digest chain detects
accidental or unauthorized modification only if the expected digest is
trusted; it is not a digital signature or identity proof.

Evidence digests are references. This module does not inspect referenced
artifacts, parse proof terms, launch Lean, authenticate authors, or independently
reproduce computations. Human mathematical review remains required.

Every assessment preserves:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

The module does not solve or claim to solve any Millennium Prize Problem.
