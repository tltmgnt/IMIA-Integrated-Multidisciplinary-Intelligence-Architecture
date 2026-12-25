# W27.2 — Governed reproduction-key trust policy

**Implementation:** Trust-policy verifier and regression tests submitted; exact-head CI pending.

## Purpose

W27.1 verifies a signature when a caller supplies a public-key trust anchor. W27.2 adds a caller-supplied policy layer that determines whether a registry key is authorized for a requested scope at an explicit verification time.

## Registry contract

A policy uses schema `imia.w27-2-reproduction-key-trust-policy.v1`, a non-empty `policy_id`, and a `keys` list. Each entry declares a unique non-empty `key_id`, the `Ed25519` algorithm, base64-encoded 32-byte raw public-key bytes, authorized `scopes`, timezone-aware `not_before` and `not_after` timestamps, and optional `revoked_at`.

The verifier fails closed on malformed entries, duplicate identifiers anywhere in the registry, unsupported algorithms, missing scope, invalid key bytes, future or expired keys, and keys revoked at or before the explicit verification time. The explicit time makes evaluation deterministic; it is not a trusted timestamp.

## API and result semantics

`verify_with_trust_policy(...)` resolves exactly one registry entry, evaluates its authorization constraints, and delegates signature plus exact-record-binding verification to W27.1.

The result distinguishes:
- `key_authorized_by_supplied_policy`: the selected entry passed the supplied policy checks;
- `signature_valid`: W27.1 verified the signature and record bindings;
- `valid`: both policy authorization and signature/binding verification succeeded.

An authorized key can still produce an invalid signature. These fields must not be conflated.

## Trust limits

The policy is supplied by the caller and is not itself signed or authenticated by this module. A malicious or stale policy can authorize the wrong key or omit a revocation. Obtain policy bytes through an independently authenticated distribution channel and retain the exact policy artifact and digest with the audit record.

This increment does not implement policy signatures, key-owner identity proof, role/affiliation verification, hardware custody, trusted time, host attestation, key transparency, independent reproduction, or scientific validation. A valid result means only that the signature verifies under a key authorized by the supplied policy at the supplied time and scope.
