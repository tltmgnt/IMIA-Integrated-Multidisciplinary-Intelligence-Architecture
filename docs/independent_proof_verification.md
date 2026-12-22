# Milestone 143 — Independent proof verification

## Purpose

Assess candidate-specific prover output against separately supplied checker
attestations. The assessment requires a successful registered execution and
matching theorem/source/statement bindings. It does not execute Lean itself.

## Verification policy

By default, at least two passing attestations are required. They must identify
distinct verifier IDs and distinct checker profiles. Each attestation must bind
to the same candidate, execution-result digest, exact statement digest, source
digest, and theorem name. Imported axioms must be contained in the caller's
explicit allowlist (empty by default).

Outcomes:
- `VERIFIED`: configured count of distinct, matching PASS attestations;
- `REJECTED`: at least one matching checker reports FAIL;
- `INCONCLUSIVE`: at least one matching checker is inconclusive;
- `INSUFFICIENT_INDEPENDENT_EVIDENCE`: too few valid independent attestations;
- `BLOCKED_NO_SUCCESSFUL_EXECUTION`: no registered EXECUTED attempt exists.

The most recent successful execution for the candidate is assessed. Earlier
attempts remain in the append-only execution registry.

## Integrity limitations

Attestation SHA-256 digests detect record mutation but are not digital
signatures. Verifier IDs and checker-profile names are assertions supplied by
the caller, not cryptographically authenticated identities. A deployment must
authenticate checker services, isolate their environments, pin toolchains,
record complete imports/axioms, and protect signing keys before treating these
attestations as high-assurance independent verification.

The checker must establish that the named theorem was checked against the
registered source and exact formal statement. This module verifies the declared
bindings and policy; it cannot independently prove those declarations true.

## Acceptance boundary

An assessment status of `VERIFIED` means the configured evidence policy was
satisfied. The result deliberately retains `proof_validity=NOT_VERIFIED` and
`claim_state_mutated=false`. No proof claim or obligation is advanced. Formal
proof acceptance remains a separate integrity, provenance, and governance gate.

## Tests

```bash
python -m unittest discover -s tests -p test_independent_proof_verification.py -v
```

Tests use synthetic attestations and a fake execution runner; they do not invoke
Lean or establish a real mathematical theorem.
