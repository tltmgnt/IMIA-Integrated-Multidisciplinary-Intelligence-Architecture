# TGA-Ω M2.7 — Independent verification

## Scope

M2.7 adds an independently reproducible evidence check over one exact M2.2
transformation plan, one exact M2.5 static dry-run report, and one M2.6
signed authorization receipt. The verifier independently recomputes the
plan digest, operation dependency ordering, declared resource estimates,
budget result, and dry-run digest. It separately revalidates the M2.6
authorization signature and policy.

The independent verifier signs a domain-separated receipt that binds all
three evidence digests. The verifier must use a different enrolled key and
a different reviewer name from the authorizer. Key registry validity and
revocation are checked at the claimed issuance and verification instants.

## Interface

- `independent_verification_signing_payload(...)` creates the exact bytes
  to be signed by the independent verifier.
- `create_independent_verification_receipt(...)` reproduces the plan and
  dry-run and authenticates the verifier signature.
- `validate_independent_verification_receipt(...)` repeats the checks and
  verifies that the receipt matches the exact evidence and current key policy.

## Assurance boundary

`INDEPENDENTLY_REPRODUCED` means a distinct enrolled reviewer key signed
that the plan and dry-run passed the implemented reproduction checks and
that the M2.6 approval receipt verified. It does not establish real-world
identity, expertise, freedom from conflicts, trusted time, runtime behavior,
truth of caller-declared estimates, theorem correctness, or mathematical proof.
The independent implementation is separate from the M2.2/M2.5 calculation
path but still uses the shared Ed25519/key-policy verifier for authentication.

The production trusted-reviewer registry remains empty. Test fixtures use
ephemeral keys only and do not enroll production reviewers. A successful
reproduction does not authorize execution, issue a TECT-X decision, or close
a TGA gap. The receipt preserves `execution=NOT_AUTHORIZED`,
`tect_x_decision=NOT_ISSUED`, and `gap_closure=NOT_AUTHORIZED`.

## Validation coverage

Tests cover exact reproduction, changed evidence, authorizer/verifier
separation, rejected authorization, verifier-key revocation, receipt
tampering, and authority escalation.
