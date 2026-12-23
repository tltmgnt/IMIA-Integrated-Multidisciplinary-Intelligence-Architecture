# Milestone 32 — Independent Mathematical Proof Reproduction & Cross-Environment Assurance Ω

## Objective
Strengthen the existing two-run comparison into a fail-closed, authenticated cross-runner evidence protocol. A second environment label is not sufficient evidence of independence.

## Implemented
- Adds HMAC-SHA256 signed run attestations with a configured trust-root key ID, runner identity, environment identity, and campaign challenge ID.
- Verifies signatures, campaign binding, source hash, Lean version, dependency manifest, signed isolation assertion, environment fingerprint, and source-bound complete axiom audit.
- Requires distinct runner IDs, environment IDs, trust-key IDs, and environment fingerprints before reporting an independent match.
- Distinguishes invalid attestations, insufficient independence, source/compiler disagreement, dependency/toolchain drift, and axiom-set disagreement.
- Extends ProofRegistry accepted reproduction statuses so negative assurance outcomes remain auditable.
- Keeps claim state unchanged; reproduction is evidence about reproducibility, not mathematical truth or automatic claim acceptance.

## Trust and security boundaries
- HMAC is symmetric authentication. Each trusted runner key must be provisioned and protected outside the repository; do not commit secrets. Production deployments should use isolated runner-specific secrets or move to asymmetric signatures backed by managed identities.
- A signed isolation_attested field is a runner/operator assertion, not hardware-backed proof of isolation. Distinct IDs and fingerprints reduce accidental conflation but cannot prove that infrastructure is uncompromised or controlled by independent operators.
- The protocol consumes reports collected by external runners; this PR does not provision CI machines, execute Lean remotely, or independently validate the host.
- The campaign challenge prevents accepting a report signed for a different campaign, but deployments must issue unique unpredictable campaign IDs and protect trust-root rotation.
- Axiom audit digest integrity is checked, but an audit is only as trustworthy as the runner and audit implementation that produced it.
- No theorem is generated, no semantic equivalence is inferred, and no claim is promoted.

## Validation
Focused tests cover valid signed reproduction, report tampering, challenge mismatch, duplicate runner/key, duplicate environment fingerprint, axiom disagreement, audit tampering, registry persistence, and no claim promotion. Test execution and CI status must be reported separately from test authorship.
