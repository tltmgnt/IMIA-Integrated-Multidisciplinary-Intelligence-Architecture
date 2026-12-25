# B11 — Unified Nakajima Quiver Assurance Dossier

## Purpose

B11 adds a claim-scoped adapter consolidating B0–B10 evidence into one
deterministic, machine-readable dossier. It does not add another benchmark,
rerun computations, authenticate external CI, or certify a mathematical theorem.

The dossier records the exact claim, declared mathematical domain, benchmark
and reference implementation identities, versions, seeds, fixture counts,
validation commit binding, reproducibility manifests, gauge checks, review
snapshot, unresolved obligations, and SHA-256 evidence fingerprint.

## Separate assurance gates

1. Software validation: every benchmark run must report success bound to the
   exact expected commit SHA.
2. Reproducibility: replay must match seed and fixture manifest digests.
3. Reference independence: at least two implementations and explicit
   independence declarations are recorded. This is reported provenance, not
   cryptographic proof of independence.
4. Independent mathematical review: the review snapshot must identify a
   reviewer, report digest, verified status, and exact reviewed commit.

Any unmet gate leaves the claim BLOCKED. The adapter does not authenticate CI
provider records, reviewer identities, or signatures. A trusted host or human
process must verify those before supplying snapshots.

## Mathematical scope

Each dossier declares quiver type, base field, exact coefficient domain,
dimension vectors, stability convention, and moment-map convention.
Benchmark records retain exact domain, implementation/version, source commit,
seeds, fixture count, result digest, and explicit moment-map, stability,
gauge-covariance, and gauge-invariance checks.

## Fingerprints and limits

The fingerprint is SHA-256 over canonical UTF-8 JSON with sorted keys, compact
separators, and non-finite numbers rejected. It detects changes relative to
retained bytes; it does not prove authorship, authenticate upstream artifacts,
or provide WORM storage.

Even a fully gated dossier is only SUPPORTED_WITHIN_DECLARED_FINITE_SCOPE.
It does not prove global Nakajima geometry, a categorical or GIT quotient,
smoothness, dimension, symplectic structure, or a general theorem. A theorem
claim requires a separate exact statement, assumptions, proof artifact, and
independent review of statement fidelity.

## API

Use imia.quiver_assurance.build_quiver_assurance_dossier(...) to build a dossier
and verify_dossier_fingerprint(...) to verify its canonical digest. Missing
evidence is never inferred from another benchmark or an aggregate CI badge.
