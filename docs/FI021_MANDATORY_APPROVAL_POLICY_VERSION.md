# FI-021 — Mandatory approval policy-version requirement

## Problem

FI-018 introduced host-supplied policy versions and FI-020 wired an optional expected version into authoritative reconciliation. Because the argument defaulted to `None`, a caller could invoke reconciliation without any version comparison. The guard would then verify receipt integrity and key status against whatever process-local policy happened to be loaded, without establishing that it matched the caller's required policy epoch.

## Change

- Make `required_policy_version` a required keyword-only argument to `reconcile_authoritative_approval`.
- Preserve exact-match semantics: missing, lower, or higher loaded versions fail closed.
- Ensure policy failures are returned before the event journal is read.
- Update repository tests to declare the expected host policy version explicitly.

## Operational contract

The caller must obtain the expected version from its authoritative host policy source and pass it on every reconciliation. This change does not establish that the caller's value is authentic, fresh, monotonic, or independently protected against rollback. The guard's `receipt_policy_version` and revoked-key set remain process-supplied configuration. Signed policy provenance, distribution, and anti-rollback protection remain separate work.

## Assurance boundary

Tests can establish that omission is impossible through this API and that the exact expected version is enforced by the current guard implementation. They do not prove that a host supplied the correct expected version, that all callers outside this repository use the API, or that policy configuration is authentic or synchronized across hosts. No authorization, retry, storage mutation, or evidence promotion is inferred.
