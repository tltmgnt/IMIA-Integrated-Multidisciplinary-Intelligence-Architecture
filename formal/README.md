# IMIA Formal Proof Workspace

This directory is reserved for proof-assistant projects and proof artifacts.

## Initial target

Use Lean 4 with Mathlib for the first integration pilot, subject to a pinned
toolchain and reproducible dependency lock. The initial pilot must formalize
definitions and established supporting lemmas before attempting a major open
conjecture.

## Integrity rules

- Never use `sorry`, admitted goals, or undocumented axioms in a result marked
  verified.
- Record the exact theorem statement, imports, axioms, Lean version, Mathlib
  revision, build command, and build output.
- Keep conjectures and generated candidate proofs in a separate unverified area.
- A successful build only verifies the encoded theorem relative to the imported
  axioms and libraries; human review must establish that the encoding matches
  the intended mathematical statement.
- Do not claim a Millennium solution from a partial formalization, finite
  computation, or restricted special case.

The actual Lean project and CI compilation job will be added in the next
milestone after selecting the first problem-specific pilot and pinning versions.
