# Symbolic Polynomial Identity Assurance

## Scope

The adapter in `src/imia/symbolic_identity_assurance.py` compares finite sparse
polynomials with rational coefficients in the polynomial ring
\(\mathbb{Q}[x_1,\ldots,x_n]\). It first validates and canonicalizes the
input using IMIA's exact sparse-ℚ polynomial representation, then compares
independently constructed SymPy `Poly` values over `QQ`.

This is deliberately narrower than general symbolic algebra. It does not
accept rational functions, negative exponents, radicals, transcendental
functions, implicit domain restrictions, or floating-point coefficients.

## Evidence recorded

Each assessment returns:

- the normalized left and right expressions;
- the explicit variable set and coefficient field;
- SymPy name, version, exact comparison method, and a SHA-256 evidence
  fingerprint;
- a versioned `SYMBOLIC_IDENTITY` claim dossier;
- domain checks and a statement that polynomial inputs have no denominator
  singularities;
- the result of the independent exact-algebra comparison.

A mismatch is reported as an identity failure and leaves the proof obligation
unresolved. It is not mislabeled as a numeric counterexample.

## Fail-closed governance

Even when the two exact polynomial objects compare equal, the dossier remains
`BLOCKED` because software tests and mathematical review are not performed by
the adapter. The result is computational corroboration, not a theorem
certificate, formal proof, or human mathematical review.

The gate never asserts scientific truth, promotes a claim, or mutates TECT
epistemic state. A reviewer must assess the mathematical statement, intended
semantics, assumptions, and any application-specific interpretation.

## Reproduction

Install the optional test dependencies and run:

```bash
pip install -e ".[dev,sympy-test,annotation-test]"
pytest -q tests/test_symbolic_identity_assurance.py tests/test_symbolic_polynomial.py tests/test_symbolic_polynomial_sympy.py tests/test_symbolic_polynomial_oracle.py
ruff check src/imia/symbolic_identity_assurance.py tests/test_symbolic_identity_assurance.py
```

The differential tests are seeded and compare exact rational arithmetic. Their
success establishes software consistency on the exercised cases, not a proof
of the adapter's correctness for every possible input.
