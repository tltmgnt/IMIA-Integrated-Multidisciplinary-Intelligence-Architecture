# Longitudinal Research Memory and Reproducibility Tracking

## Purpose

Milestone 164 adds a deterministic, append-only research event ledger. It preserves what was proposed, tested, challenged, reproduced, or superseded and the exact mathematical statement and source revision each event concerns.

## Data model

Each immutable `ResearchMemoryEvent` records:
- Canonical problem, statement ID/version, statement SHA-256, and source SHA-256.
- Candidate ID, research track, event type, and descriptive rationale.
- Explicit parent event IDs and optional supersession reference.
- Optional evidence digest and reproducibility-manifest digest.
- Contiguous sequence, previous-event digest, and event digest.

The ledger digest commits to the ordered event sequence. Canonical JSON uses sorted keys, compact separators, UTF-8, and rejects non-finite numeric values. Appending validates the existing ledger and all parent references before returning a new ledger; it never mutates an earlier ledger.

## Event vocabulary

Supported event types include hypothesis proposal/update, experiment recording, candidate support/refutation/inconclusive outcomes, counterexample, formal evidence, independent review, reproduction, and supersession.

Reproduction records require a reproducibility manifest digest. The manifest itself is represented by a caller-supplied digest; this module does not inspect or execute the environment.

## Staleness and retrieval

`assess_research_memory` compares each event's statement version, statement digest, and source digest against a caller-supplied current binding. A mismatch is reported as stale; historical records remain unchanged. `query_research_timeline` filters deterministically by problem, candidate, track, and event type.

A stale record is not erased or rewritten. A new event can supersede it while retaining the original event as an explicit parent.

## Safety and limitations

- Hash chains detect accidental or unauthorized changes only when the expected ledger digest is retained independently; hashes do not authenticate authors or provide trusted timestamps.
- Parent links and sequence order establish ledger-local structure, not causal truth.
- Evidence and reproducibility manifests are referenced by digest, not independently verified or re-executed here.
- Reviewer, runner, and environment identities remain caller-supplied.
- Reproducibility is not mathematical correctness.
- No Lean execution, proof checking, theorem acceptance, or claim-state transition occurs.

Every assessment preserves `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.
