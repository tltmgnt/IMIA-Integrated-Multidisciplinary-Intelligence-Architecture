# M68 — Frozen-input reference verification harness

## Purpose

M68 adds a reusable execution boundary for comparing a candidate implementation with a separately identified reference implementation on the exact same content-addressed input fixture. The harness is problem-agnostic: an execution/comparison primitive, not a mathematical model or proof engine.

## Protocol

1. Build a frozen case with a stable case ID, problem ID, contract version, JSON inputs, and SHA-256 of canonicalized inputs.
2. Validate the envelope and recompute the input digest before execution.
3. Require distinct candidate/reference implementation IDs, author identities, and source digests.
4. Give each runner a separate deep copy of the same frozen inputs.
5. Canonicalize both JSON outputs and compare exact bytes.
6. Emit MATCH, MISMATCH, or INCONCLUSIVE with input/output digests and implementation metadata.

Runner exceptions and non-JSON outputs are INCONCLUSIVE, never silently converted to matches.

## Assurance boundary

A MATCH means only that the two supplied callables returned byte-equivalent canonical JSON outputs for this one frozen input case. It does not establish independent design/authorship, verified identities, source provenance, model fidelity, correctness, generalization, or proof of any conjecture or theorem.

The harness rejects identical declared IDs, author labels, and source digests, but distinct labels/digests are metadata checks, not proof of independence. Identity enrollment, source review, execution isolation, and reviewer qualification remain external governance requirements. M68 never promotes claims.

## Current scope

The unit tests exercise a generic fixture and synthetic runners. They are not independent reproductions of the six IMIA research campaigns. Problem-specific reference implementations must be authored separately, reviewed, and registered before any campaign can report a genuine independent comparison.
