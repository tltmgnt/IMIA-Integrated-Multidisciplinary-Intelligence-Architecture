# UMRE-Ω external SymPy differential reference

The optional `sympy-test` dependency provides a separate CI reference layer for
exact polynomial arithmetic. The dedicated GitHub Actions job installs the
extra and compares the IMIA rational-polynomial implementation with SymPy's
`Poly` over `QQ`.

The deterministic test suite uses seed `20261224` for 120 generated
multivariate polynomial pairs and checks normalization, addition,
multiplication, differentiation, and exact rational evaluation. A targeted
fixture covers cancellation, zero polynomials, and rational coefficients.

Run locally with:

```bash
pip install -e ".[dev,sympy-test]"
pytest tests/test_symbolic_polynomial_sympy.py
```

## Assurance limits

SymPy is an external computer-algebra implementation, which reduces dependence
on the in-repository oracle but is not an independent human audit or a formal
proof. Both systems can share mathematical specification errors, and the
generated test set is finite. Passing this job supports agreement on the
tested fixtures and operations over the rationals; it does not establish
universal correctness, solve general polynomial equations, or prove any
Millennium Prize conjecture. Lean proofs remain limited to the exact
propositions encoded and checked in the formal project.
