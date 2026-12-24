# BURA-Ω W10.3 — Independent Verification Boundary

## Purpose

W10.3 adds a fail-closed interface for checking outputs produced during an
open-ended BURA research cycle. A research generator and an independent verifier
are separate injected components. The verifier receives a detached snapshot of
the result, the source evidence references, and a canonical SHA-256 digest.

## Contract

```python
from imia.bura_verification import (
    BURAIndependentVerifier, VerificationRequest,
)

request = VerificationRequest.from_artifact(
    result_id="result-001",
    generator_id="research-agent-001",
    artifact={"candidate": {"value": 42}},
    evidence_refs=("evidence://run-001",),
)
record = BURAIndependentVerifier().verify(request, independent_checker)
```

A verifier must expose a non-empty `verifier_id` different from `generator_id`
and implement `verify(request)`. Its assessment must identify that same verifier,
return the exact checked artifact digest, state a supported disposition, provide
a rationale, and cite verification evidence.

## Dispositions

- `REPRODUCED`: the injected verifier reports successful reproduction.
- `REJECTED`: the injected verifier reports a failed check or contradiction.
- `INCONCLUSIVE`: the injected verifier cannot resolve the result.
- `BLOCKED`: preconditions, identity, evidence, digest, or verifier execution fail.

The library validates the report contract; it does not independently establish
that a verifier's implementation is genuinely independent, competent, secure,
or scientifically adequate. Distinct identity strings are a minimum guard, not
proof of organizational or implementation independence. Production deployments
should bind verifier identity to reviewed code/build provenance and isolate its
execution environment.

## Assurance boundary

- Missing verifier, missing source evidence, missing verification evidence,
  same generator/verifier identity, digest mismatch, malformed assessment, or
  verifier exception produces `BLOCKED`.
- The original artifact is not mutated; verifier receives a detached copy.
- The record preserves source and verifier evidence references separately.
- No claim status is changed and no knowledge is promoted automatically.
- `REPRODUCED` is a verifier-reported computational disposition, not a theorem
  proof, universal mathematical result, or scientific truth assertion.
- SHA-256 provides content-integrity comparison, not authenticity or provenance.

This interface is a recordable verification boundary. It does not claim that the
six research campaigns have been independently verified, nor that an external
checker has run until an actual verifier is configured and invoked.
