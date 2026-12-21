# IMIA Formal Proof Workspace

This directory is reserved for proof-assistant projects and proof artifacts.

## Initial target

Use Lean 4 with Mathlib for the first integration pilot, subject to a pinned toolchain and reproducible dependency lock. Begin with definitions and established supporting lemmas rather than attempting a major open conjecture immediately.

## Integrity rules

- Never use `sorry`, admitted goals, or undocumented axioms in a result marked verified.
- Record the exact theorem statement, imports, axioms, Lean version, Mathlib revision, build command, and output.
- Keep conjectures and generated candidate proofs in a separate unverified area.
- A successful build verifies the encoded theorem relative to imported axioms and libraries; human review must establish that the encoding matches the intended statement.
- Do not claim a Millennium solution from a partial formalization, finite computation, or restricted special case.

The Lean project and CI compilation job are deferred until the first problem-specific pilot and toolchain versions are selected.
