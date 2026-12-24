# UMRE-Ω exact rational symbolic polynomial layer

## Scope

The imia.symbolic_polynomial module adds exact polynomial algebra over the
rational numbers (Q), using Python integer-backed fractions. It provides
canonical normalization, addition, multiplication, differentiation, exact
evaluation, and normalized polynomial equality.

## Representation

A term is an object with coefficient and powers. Coefficients may be
integers or reduced on output to { "numerator": n, "denominator": d }.
Powers maps variable names to non-negative integer exponents. Zero terms and
zero exponents are removed; like monomials are combined; terms are sorted
deterministically.

## API

    from imia.symbolic_polynomial import (
        normalize_polynomial, add_polynomials, multiply_polynomials,
        differentiate_polynomial, evaluate_polynomial, equivalent_polynomials,
    )

All arithmetic and evaluation are exact. Polynomial equality is decided by
canonical coefficient collection and monomial ordering, not numerical
sampling.

## Assurance boundary

This is a symbolic polynomial algebra kernel, not a computer algebra system
for arbitrary expressions. It does not implement rational functions,
denominators containing variables, radicals, transcendental functions,
integration, equation solving, Gröbner bases, quantifier elimination, or
unrestricted theorem proving. Algebraic identity checking applies only after
both inputs have been successfully parsed as finite polynomials over Q.
No independent CAS oracle or Lean proof certificate is included in this
increment. Tests establish implementation behavior on declared fixtures,
not correctness for every possible execution or mathematical discovery.
