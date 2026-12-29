# IMIA-ALR Ω Evidence Packaging and Adversarial Validation

This milestone adds a deterministic evidence-bundle format and mutation-based
adversarial checks for the simulation research pipeline.

## Evidence bundle

`create_evidence_bundle(specification, execution_result, provenance=...)`
creates a JSON-compatible package containing the experiment specification,
execution result, caller-supplied provenance labels, creation timestamp, and
SHA-256 content digest.

`validate_evidence_bundle(bundle)` recomputes the digest and independently
checks required fields, experiment/sample bindings, synthetic measurement
markers, finite values, iteration dispositions, anomaly absence, deterministic
replay flags, guarded execution-ledger hash chain, and non-promotion of claims.

A valid result is labelled `SOFTWARE_EVIDENCE_VALIDATED`. This means only that
the package passed these deterministic software checks.

## Adversarial mutation suite

`run_adversarial_evidence_checks(bundle)` tests six mutation classes:
measurement tampering, physical-mode spoofing, claim promotion, sample
provenance removal, event-ledger tampering, and removal of the synthetic
measurement marker. Each attack is applied to an isolated copy of the bundle.

## Important limitations

- SHA-256 detects changes relative to the retained digest; it does not prove
  who created the bundle or prevent an attacker from replacing both content
  and digest.
- Provenance labels are caller-supplied and are not authenticated.
- Simulation outputs are synthetic, not physical measurements.
- The adversarial suite is deterministic mutation testing, not a penetration
  test, formal security proof, or independent verifier implementation.
- Passing evidence validation does not prove a scientific claim or novelty.
- Human review remains mandatory; scientific claims are never automatically
  promoted.

## Verification

```bash
python -m pytest -q tests/test_alr_evidence.py
```
