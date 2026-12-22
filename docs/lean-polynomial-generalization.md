# Lean polynomial generalization

The exporter generates a closed Lean 4 theorem for every integer input using
Horner evaluation of ascending-order integer coefficient lists. It also proves
a reusable congruence lemma. It accepts only reconstructed, verified identity
certificates and enforces an export size budget.

Run `python -m imia.lean_generalization > Generalization.lean` and then
`lean Generalization.lean` with the repository toolchain. The unit test invokes
Lean when it is installed; otherwise the Lean-specific test is skipped.

Export alone is not formal verification. The source proves evaluation equality
for the exact coefficient lists, not arbitrary polynomial identities or any
Millennium Prize Problem. It does not establish a link to an independently
specified mathematical problem. Review the representation and run Lean before
accepting the theorem. This module does not yet register Lean execution
evidence in the transactional discharge system.
