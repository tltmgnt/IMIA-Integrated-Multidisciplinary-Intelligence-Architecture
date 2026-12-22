# IMIA Milestone 173 — Research Reproducibility and External Validation

## Purpose

This milestone records reproducibility specifications and compares independently
declared rerun reports against an exact experiment manifest. It adds a separate
external validation record bound to the manifest and the exact run IDs reviewed.

## Manifest binding

An immutable manifest binds task/campaign/problem/candidate identity, statement
ID/version/digest, source and input-manifest digests, code revision, declared
environment and toolchain digests, dependency-lock and configuration digests,
random seed, comparison policy, and resource limit.

## Run comparison

Each run records a declared executor, environment digest, outcome, artifact
inventory (logical ID, media type, byte size, SHA-256), named numeric metrics,
and log digest. A rerun is considered independent only when its declared
executor ID differs from the original. Exact mode requires identical artifact
inventories and metric values. Numeric-tolerance mode still requires identical
artifact inventories and metric names, and applies the manifest's explicit
absolute tolerance to metric values.

States are NOT_REPRODUCED, REPRODUCED, DIVERGENT, INCONCLUSIVE, and BLOCKED.
Non-successful runs and same-executor reports do not count as independent
reproduction. Divergent artifacts, environment declarations, or metrics remain
visible rather than being averaged away.

## External validation

A review is bound to one manifest and a non-empty set of registered run IDs.
The record includes reviewer and organization labels, scope, decision, findings,
and an evidence digest. SUPPORTS, CONTRADICTS, and INCONCLUSIVE remain distinct.
Reviewer identity and evidence are caller-declared, not authenticated.

## Trust boundaries

This is a registry and comparison layer. It does not launch a rerun, inspect
artifact bytes, measure the host environment, authenticate executor/reviewer
identity, verify the supplied digests against source files, or establish
scientific or mathematical truth. A different executor label is not proof of
organizational or infrastructure independence. Numeric tolerance is a declared
policy, not a domain-specific scientific validity judgment.

All assessments preserve proof_validity=NOT_VERIFIED,
theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false. A reproduced
experiment is not a proof of a theorem; an external SUPPORTS review is not
final mathematical acceptance.
