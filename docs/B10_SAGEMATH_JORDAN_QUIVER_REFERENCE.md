# B10 — Independent SageMath Jordan-quiver reference

B10 adds an independent exact-arithmetic implementation using SageMath matrices
over the rational field QQ. It independently computes the Jordan-quiver
moment map XY - YX + IJ and the smallest X,Y-invariant subspace
containing the image of I.

## Executed checks

- 48 locally generated deterministic rational fixtures compared with the
  standalone Fraction-based reference oracle.
- 24 additional fixtures transformed by invertible upper-triangular rational
  gauge matrices; checks moment-map covariance and invariance of generated-span
  rank and stability.
- Explicit zero-framing and off-shell boundary cases.
- A dedicated SageMath 10.6 container workflow runs the tests using Sage's own
  Python interpreter.

## Evidence boundary

This is finite computational differential evidence for the declared fixtures
and dimensions. It does not construct a GIT or categorical quotient, prove
smoothness, establish a global Nakajima-variety identification, or prove a
general theorem. Passing CI verifies execution of these tests only.
