# IMIA Formal Proof Workspace

The first executable proof-assistant pilot is now available in
[`formal/lean/`](lean/README.md), using a pinned Lean 4 / Mathlib toolchain.
It compiles small established identities to verify the project setup.

## Integrity rules

- Never use `sorry`, admitted goals, or undocumented axioms in a result marked
  verified.
- Record the exact theorem statement, imports, declared axioms, Lean version,
  Mathlib revision, build command, compiler result, repository commit, and
  proof-artifact hash.
- Keep conjectures and generated candidate proofs separate from checked artifacts.
- A successful build only verifies the encoded theorem relative to the imported
  axioms and libraries; human review must establish that the encoding matches
  the intended mathematical statement.
- Do not claim a Millennium solution from a partial formalization, finite
  computation, or restricted special case.

The Python evidence adapter is documented in
[`docs/LEAN_FORMAL_VERIFICATION_ADAPTER.md`](../docs/LEAN_FORMAL_VERIFICATION_ADAPTER.md).
