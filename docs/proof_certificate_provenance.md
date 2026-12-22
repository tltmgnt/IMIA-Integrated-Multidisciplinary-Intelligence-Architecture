# Milestone 144 — Proof certificate and provenance integration

## Purpose

Create a deterministic manifest connecting one exact source artifact to its
candidate, theorem statement, registered execution record, and independent
checker attestations. This is a provenance package, not a Lean kernel
certificate format and not an acceptance decision.

## Creation requirements

Certificate creation requires:
- registered candidate execution with status EXECUTED;
- exact source bytes whose SHA-256 equals the source digest recorded at execution;
- theorem statement identical to the candidate-to-claim binding and execution
  statement digest;
- independent verification assessment currently equal to VERIFIED;
- checker attestation IDs and digests retained in the manifest.

The manifest records problem and claim IDs, candidate, theorem name and
statement, artifact/source digests, execution result digest, runner identity and
profile, declared Lean version, checker attestation IDs/digests, and the
verification policy.

## Revalidation

validate_proof_certificate checks the manifest digest, exact artifact bytes,
registered execution provenance, checker-attestation digests, and current
independent-verification assessment. It detects missing or changed inputs and
stale execution evidence.

certificate_to_dict exports deterministic JSON-compatible data. Store the
source artifact, certificate manifest, and checker attestations together in an
immutable, access-controlled artifact store. This module does not provide
persistence, signatures, trusted timestamps, or remote identity authentication.

## Epistemic boundary

The manifest retains proof_validity=NOT_VERIFIED. Its verification_status
VERIFIED means only that the configured checker evidence policy was satisfied
and revalidated. It does not establish that verifier identities are authentic,
that checker environments are truly independent, or that the theorem solves
its original mathematical problem. A separate formal integrity and acceptance
gate remains mandatory.

## Tests

Run:
python -m unittest discover -s tests -p test_proof_certificate.py -v

Tests use synthetic source bytes and fake runner/checker attestations. They do
not execute Lean or prove a mathematical theorem.
