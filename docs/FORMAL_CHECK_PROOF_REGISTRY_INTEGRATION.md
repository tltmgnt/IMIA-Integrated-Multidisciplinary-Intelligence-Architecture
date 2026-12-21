# Formal Check Evidence in the Proof Registry

## Purpose

Lean formal-check results can now be attached to an existing IMIA claim in the
proof registry. This connects proof-artifact provenance to dependency tracking
without treating a compiler result as scientific acceptance.

## Register a check

```python
from imia.formal_verification import (
    create_formal_check_record,
    register_formal_check,
)
from imia.proof_registry import Claim, ProofRegistry

registry = ProofRegistry(claims=[
    Claim("claim-1", "The stated mathematical proposition", "PROPOSED")
])

record = create_formal_check_record(
    "formal/lean/IMIA/Basic.lean",
    theorem_name="IMIA.nat_add_zero",
    theorem_statement="for every natural number n, n + 0 = n",
    lean_version="leanprover/lean4:v4.37.1",
    mathlib_revision="v4.37.1",
    imports=("Mathlib",),
    axioms=(),
    compiler_result="success",  # only after an actual successful Lean build
)
updated = register_formal_check(
    registry, "claim-1", record, evidence_id="lean-check-001"
)
```

## Behavior

- The formal-check record is stored in `ProofRegistry.formal_checks`.
- Its evidence ID is added to the linked claim's `evidence_ids` and its
  provenance includes a `formal-check:<id>` reference.
- Passing, failed, and not-run checks are all retained distinctly.
- The claim's state is never changed by registration.
- Duplicate evidence IDs, unknown claims, invalid statuses, and malformed
  SHA-256 hashes are rejected.
- Registry serialization round-trips the formal-check evidence.
- Dependency invalidation preserves the formal-check records while reopening
  supported or reproduced downstream claims for review.

## Assurance boundary

A successful Lean build checks the encoded declaration in the selected
environment. It does not independently establish that the declaration matches
the intended natural-language claim, that the recorded axiom list is complete,
or that the overall scientific claim is true. Statement-fidelity, axiom, and
independent review remain required. TECT-X promotion remains a separate
governed decision.
