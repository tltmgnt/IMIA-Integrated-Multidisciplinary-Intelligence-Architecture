# W27.2 — Governed reproduction-key trust policy

**Implementation:** Trust-policy verifier and regression tests submitted; exact-head CI pending.

## Purpose

W27.1 verifies a signature when a caller supplies a public-key trust anchor. W27.2 adds an explicit policy layer that decides whether a registry entry is authorized for a requested scope at a caller-declared verification time.

## Registry contract

A policy uses schema `imia.w27-2-reproduction-key-trust-policy.v1`, a caller-defined `policy_id`, and a `keys` list. Each entry declares a unique `key_id`, `Ed25519` algorithm, base64-encoded 32-byte raw public key, authorized `scopes`, timezone-aware `not_before` and `not_after` timestamps, and optional `revoked_at`.

The verifier fails closed on duplicate/missing identifiers, malformed policy, invalid key bytes, unsupported algorithms, missing scope, future/expired keys, and keys revoked at or before the explicit verification time. The explicit time makes policy evaluation deterministic; it is not a trusted timestamp.

## API

`verify_with_trust_policy(...)` resolves exactly one registry entry, enforces scope and validity/revocation, then delegates signature and record-binding verification to W27.1.

## Trust limits

The policy is supplied by the caller and is not itself signed or authenticated by this module. A malicious or stale policy can authorize the wrong key or omit a revocation. Obtain policy bytes through an independently authenticated distribution channel and retain the exact policy artifact/digest with the audit record. This increment does not implement policy signatures, key-owner identity proof, role/affiliation verification, hardware custody, trusted time, host attestation, key transparency, or scientific validation. A valid result means only that the signature verifies under a key authorized by the supplied policy at the supplied time and scope.
