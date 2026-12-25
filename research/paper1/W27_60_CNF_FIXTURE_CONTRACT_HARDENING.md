# W27.60 — CNF fixture-contract hardening

## Change

The Rust consumer of `IMIA-CNF-FIXTURES-V1` now enforces the complete named
fixture contract emitted by the Lean exporter:

- `satisfying_assignment`
- `rejecting_assignment`
- `empty_formula`
- `empty_clause`
- `zero_variable_unit`

Unknown names are rejected immediately. Duplicate names remain rejected, and
after row validation the consumer reports every required fixture that is
missing. A successful verification therefore means all five required cases
were present and each Rust result agreed with the Lean-generated expected bit.

## Tests

Rust unit tests cover a complete valid five-row set, an incomplete set,
unknown fixture names, duplicate names, malformed rows, incorrect expected
results, and noncanonical formula encodings. Fixture formula encodings are
generated with the Rust encoder in tests; expected results are independently
specified to match the Lean exporter examples.

## Assurance boundary

This is a finite differential check over the five named fixtures. It improves
protocol completeness and prevents accidental partial fixture files from
passing. It is not a universal Rust/Lean refinement theorem, a proof of
general CNF correctness, or a P-versus-NP or polynomial-time result. Lean
remains the source of the exported expected-result bits and the formal
mathematical claims.
