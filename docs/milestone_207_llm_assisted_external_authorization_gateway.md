# IMIA Milestone 207 — LLM-Assisted External Authorization and Cryptographic Trust Gateway

## Purpose

Provide a strict authorization boundary for research-gap closure. LLMs can prepare dossiers and issue advisory analysis, but they cannot grant authority, create signatures, or satisfy the trust checks.

## Architecture

1. **LLM advisory layer:** reviews completeness, summarizes evidence, lists concerns, and recommends whether a package is ready to submit. The output is explicitly marked advisory and non-authorizing.
2. **External authority registry:** the caller supplies a trusted lookup returning the authority's identity, organization, key ID, role, permitted scopes, active/qualified status, and revocation state.
3. **Signed decision:** the external authority signs a canonical payload binding problem, gap, exact package digest, evidence digest, decision, authority, organization, scope, issue/expiry times, nonce, and rationale digest.
4. **Cryptographic verifier:** an injected trusted public-key verifier validates the signature over canonical unsigned payload bytes.
5. **Replay protection:** an injected nonce consumer must atomically reject reuse. A production deployment needs durable, shared, transactional storage and a defined retention policy.
6. **IMIA callback adapter:** `make_gap_closure_verifier` adapts the strict verifier to Milestone 206's `(gap_id, authorization_digest) -> bool` callback.

## Fail-closed rules

Authorization is rejected for unknown, inactive, unqualified, or revoked authorities; identity, organization, key, role, or scope mismatches; bad signatures; mismatched problem/gap/package/evidence; future or expired decisions; replayed nonces; unavailable trust services; or non-authorizing decisions.

## LLM limitations

The LLM advisory object has no signature authority and is hard-coded to `authorization_granted=False`. Model output must be treated as untrusted input, validated against schemas, and never used as the authority registry or cryptographic verifier.

## Trust and deployment boundaries

This module defines interfaces; it does not ship a real institutional registry, key-management system, public-key algorithm, durable nonce database, reviewer credentialing service, or LLM inference service. Those must be supplied and independently governed. The nonce callback must be atomic across concurrent workers. The injected signature verifier must use vetted public-key cryptography and trusted key rotation/revocation policy.

## Proof-state invariants

Authorization applies only to a research-gap workflow transition. It does not prove a theorem or certify a Millennium Problem. `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false` remain invariant.

## Tests

Twenty-five synthetic tests cover advisory non-authority, identity and scope checks, signatures, expiry, nonce replay, digest binding, callback adaptation, and proof-state invariants. Tests are authored; execution and CI status must be reported separately.
