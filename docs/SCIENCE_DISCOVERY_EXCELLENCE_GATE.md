# Science Discovery Ω — Excellence Gate

## Purpose

This milestone adds a deterministic acceptance gate for scientific discovery dossiers. It upgrades IMIA's assurance pipeline from scheduling and recording evaluations to applying explicit, fail-closed criteria before a versioned claim can be labelled `SUPPORTED`.

## Decision model

- `SUPPORTED`: every configured evidence, reproducibility, adversarial, uncertainty, provenance, and governance gate passes.
- `INCONCLUSIVE`: required evidence or validation is missing, incomplete, or failed operationally.
- `REJECTED`: explicit falsification is recorded. A missing test is not falsification.
- A material change to the claim, artifact, source evidence, method, or environment requires a new version and revalidation.

## Hard gates

1. Stable claim identity, explicit hypothesis, and versioned artifact.
2. Complete provenance and a reproducibility package.
3. Pre-registered method, quantified uncertainty, and counterevidence review.
4. Traceable evidence at every configured required tier.
5. Independent replications meeting the configured threshold.
6. Adversarial tests meeting the configured threshold with no failed challenge.
7. Verified governance authority supplied by an external verifier.

The default policy requires two independent reproductions, at least one adversarial test, primary traceable evidence, and verified governance authority. Policies may be adjusted for a domain, but changes must be explicit and recorded.

## Security and epistemic boundary

This module does not authenticate authority by itself. It fails closed unless an external verifier is supplied and returns true for the authority record. The verifier must validate signatures/identity, scope, revocation, and reviewer authorization. A boolean supplied by an untrusted caller is not sufficient.

The score measures dossier gate completion, not probability of truth, novelty, scientific importance, or real-world effect. `SUPPORTED` is a governed evidence state, not a declaration of absolute truth. Inputs must link to immutable artifacts and independently inspectable records in production.

## Integration contract

Call `evaluate_discovery(dossier, policy=..., authority_verifier=...)` from the assurance controller after evidence and reproduction records are assembled. Persist the full `GateResult.to_dict()` in the evidence lifecycle audit log. Do not let a scheduler's successful job completion imply scientific acceptance.

## Validation

Run:

```sh
python -m unittest discover -s tests -p 'test_discovery_quality_gate.py'
python -m unittest discover -s tests -p 'test_assurance_execution.py'
python -m unittest discover -s tests -p 'test_assurance_scheduler.py'
```

The test suite verifies all-pass acceptance, missing replication, failed adversarial testing, fail-closed authority, explicit falsification, and policy configurability. Passing unit tests demonstrates implementation behavior, not scientific validity of any particular claim.
