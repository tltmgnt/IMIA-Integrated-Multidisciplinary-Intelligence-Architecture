# Lean integrity assessment
The adapter constructs a #print axioms command for a restricted qualified
identifier. Append it to the candidate source before invoking the Lean runner.
The assessment checks the recorded source and result identities, requires a
single matching theorem report, and compares reported axioms with a caller
allowlist. sorryAx is always prohibited.

This is a conservative parser for single-line Lean output. Unknown, missing,
ambiguous or malformed reports fail closed. Wrapped output and unsupported
identifiers may require a future adapter. Tests use synthetic reports.

## Trust boundary
The report is not authenticated by this module. A source can print misleading
messages or declare an unrelated theorem; a matching name is not semantic
correspondence. The caller must establish the intended declaration, trusted
execution provenance and actual independence. This module does not prove
mathematical validity or automatically promote a candidate to verified.
The existing independent evidence gate remains separate.

Run python -m unittest discover -s tests -p 'test_lean_integrity.py'
with the package installed.
