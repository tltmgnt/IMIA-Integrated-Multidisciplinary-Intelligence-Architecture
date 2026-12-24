# UMRE-Ω independent symbolic differential validation

This increment adds a dependency-free, separately implemented sparse-polynomial
oracle in the test suite. The reference representation is a dictionary from
sorted monomial tuples to exact Fraction coefficients. It does not call the
production normalization, addition, multiplication, differentiation, or
evaluation routines to compute expected values.

A fixed-seed differential test generates 160 multivariate rational-polynomial
pairs and compares production normalization, addition, multiplication,
differentiation, and evaluation with the reference implementation. A replay
test checks deterministic output for a fixed seed and distinct fixture streams
for distinct seeds.

## Assurance limits

This is an independent test implementation within the same repository and
runtime, not an external CAS, separately maintained package, independent human
review, or formal proof of the implementation. Shared language/runtime defects
and correlated specification mistakes remain possible. The seed and generated
cases are reproducible but finite. Results validate only the tested finite
fixtures and supported polynomial operations over Q.
