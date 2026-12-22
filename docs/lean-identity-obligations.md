# Lean identity obligations

The exporter generates a closed Lean 4 theorem of equality of two lists of
integer coefficients. It accepts only a verified identity certificate and
bounds list length and coefficient magnitude. The source contains no user
provided Lean code. The theorem is about coefficient lists, not a general
polynomial theorem or a Millennium Prize Problem.

Run with PYTHONPATH=src python -m imia.lean_identity > identity.lean,
then lean identity.lean using the repository toolchain. The CI workflow tests
the exporter and checks this example with Lean. Other exported artifacts
must be checked separately. Export always reports PENDING_EXTERNAL_CHECK;
a successful sample CI run does not discharge arbitrary obligations.

A future milestone should persist per-artifact checker results, bind them to
the exact source and toolchain, and independently validate the connection
between coefficient equality and polynomial semantics. No formal proof of
the Python exporter or checker is claimed.
