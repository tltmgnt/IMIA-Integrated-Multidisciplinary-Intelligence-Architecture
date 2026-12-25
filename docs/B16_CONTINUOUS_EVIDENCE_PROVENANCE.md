# B16 — Continuous Assurance and Evidence Provenance

B16 introduces Ed25519 verification for evidence provenance attestations. An attestation binds an artifact digest, dependency-lock digest, source commit, workflow identity, run identifier, issuer, signing-key identifier, and validity interval.

## Trust model

The verifier accepts a caller-configured trust store mapping key IDs to raw Ed25519 public keys (base64), issuer names, authorized workflow names, and revocation state. The signature covers canonical UTF-8 JSON containing the exact fields declared by the attestation schema, excluding the signature field itself.

Verification fails closed for unknown or revoked keys, unauthorized workflows, invalid signatures, revoked attestations, expired or not-yet-valid records, and commit or digest mismatches. The verifier returns a fingerprinted report and explicit blockers.

## Use

Install the optional cryptographic dependency with: pip install -e '.[annotation-test]'.

Call verify_evidence_provenance with the attestation, configured trust store, expected commit, expected subject and dependency-lock digests, and expected workflow. The caller is responsible for securely provisioning and rotating trust keys and maintaining the revocation list.

## Security and assurance limits

Ed25519 verification establishes that the signed payload was signed by the private key corresponding to the configured public key, assuming that key was provisioned securely. It does not independently query GitHub Actions, prove that the workflow ran, inspect its runner, recompute the artifact or dependency digest, authenticate a human reviewer, or validate the underlying mathematical claim.

Trust-store distribution, key custody, rotation, revocation publication, CI identity federation, and artifact retrieval remain deployment responsibilities. A valid signature is provenance evidence, not scientific or mathematical proof.
