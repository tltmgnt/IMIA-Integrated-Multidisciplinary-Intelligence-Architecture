# Lean Formal-Verification Adapter

## Purpose

The adapter records machine-checkable Lean artifacts as structured verification
evidence and preserves the boundary between a successful formal check and
acceptance of the underlying scientific claim.

## Implemented

- Pinned Lean 4 and Mathlib project under `formal/lean/`.
- Starter theorem module compiled by the dedicated CI job.
- JSON-serializable formal-check record with theorem name and exact supplied
  statement, artifact SHA-256 and byte count, Lean version, Mathlib revision,
  imports, declared axioms, build command, compiler result, and repository SHA.
- Explicit assurance flags requiring statement-fidelity, axiom, and independent
  review; mathematical claim acceptance and automatic TECT-X promotion remain
  false.
- Tests for success, failure, not-run, artifact hashing, invalid inputs, and
  JSON serialization.

## Record an artifact

```python
from imia.formal_verification import create_formal_check_record

record = create_formal_check_record(
    "formal/lean/IMIA/Basic.lean",
    theorem_name="IMIA.nat_add_zero",
    theorem_statement="for every natural number n, n + 0 = n",
    lean_version="leanprover/lean4:v4.37.1",
    mathlib_revision="v4.37.1",
    imports=("Mathlib",),
    axioms=(),
    compiler_result="success",  # only after an actual successful build
    build_command="lake build",
    repository_commit="<full commit SHA>",
)
```

The adapter does not execute Lean, inspect kernel output, discover axioms, or
prove that the supplied natural-language statement matches the Lean declaration.
Callers must populate the record from an actual build and reviewed artifact.
Never set `compiler_result="success"` based only on generated code or an
unexecuted build command.

## CI boundary

The Lean workflow installs the pinned toolchain and runs `lake build`. The
Python CI suite tests record construction independently. The two checks are
complementary: one compiles the Lean project; the other tests IMIA's evidence
recording behavior.

## Limitations

This milestone does not yet import formal-check records into the proof registry,
run a proof assistant from the Python runtime, validate theorem-statement
equivalence, or provide a problem-specific Millennium formalization. Those
require separate schema and expert-review milestones.
