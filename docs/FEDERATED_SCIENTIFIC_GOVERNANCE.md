# Federated Scientific Governance & Reproducibility Ω

Milestone 14 introduces an institution-scoped evidence exchange and review policy layer.

## Capabilities
- Institution trust records with enabled state, roles, key fingerprints, and monotonically increasing key versions.
- Signed, versioned attestation envelopes bound to a claim identifier, artifact digest, evidence digest, reviewer, role, decision, and issue time.
- Import-time verification of institution trust, key version, role, signature, time window, claim/artifact binding, conflicts of interest, and duplicate submissions.
- Evidence-exchange bundles with canonical digests and mutation detection.
- Independent-institution quorum resolution, with explicit approval, rejection, disagreement, conflicting-decision, and insufficient-review states.
- Institution-level conflict disclosures and revocation.

## Decision semantics
A quorum is a governance threshold, not a scientific truth oracle. The resolve_claim method always returns scientific_validity_established: false. The result means only that the configured policy threshold was or was not met for the specified artifact digest. A separate reproduction/verification pipeline must evaluate the underlying evidence and methods.

Repeated reviews from one institution count once. If one institution submits inconsistent decisions for the same claim and artifact, the result is CONFLICTING_INSTITUTIONAL_DECISIONS. If independent institutions disagree, the result is CROSS_INSTITUTION_DISAGREEMENT; no majority silently erases the dissent.

## Security and deployment boundary
This is a reference federation protocol, not a deployed federation service. HMAC signatures demonstrate possession of a shared secret; they do not provide non-repudiation or independently verifiable public-key identity. Institution keys are provisioned in process memory. The prototype does not integrate OIDC/SAML, PKI certificates, institutional identity providers, HSM/KMS, network transport, encryption-at-rest, remote revocation distribution, or a durable federation database.

Production deployment should use institution-controlled asymmetric signing keys, certificate or identity verification, hardware-backed key storage, authenticated transport, durable signed exchange receipts, replay protection across nodes, policy versioning, and independently audited governance administration. A trusted institution must be onboarded through an out-of-band verification process.

## Reproduction attestations
The schema accepts REPRODUCED and NOT_REPRODUCED decisions with an optional reproduction_id. This records an institution's assertion; it does not execute a reproduction. A future integration should bind that identifier to an independently archived run manifest, code/environment digest, raw data references, protocol, and verification output.

## Validation
The accompanying tests cover independent quorum, same-institution deduplication, disagreement, signature failure, key rotation, revocation, conflicts, expiry, claim/artifact binding, bundle mutation, replay, and role enforcement. Test execution and CI status must be confirmed on the pull request before merge.
