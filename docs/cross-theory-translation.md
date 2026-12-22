# Cross-theory semantic translation

This module gives an explicit translation from a finite ascending coefficient
list over the integers to an integer-valued function. The target function is
defined by exact Horner evaluation. A Lean theorem proves that equality of
source lists is preserved as equality of target functions, plus a pointwise
version for every integer input.

This is deliberately one-way. It does not prove that equality of target
functions implies coefficient-list equality, does not establish a general
polynomial-ring isomorphism, and does not translate arbitrary theorem
statements between theories. Lean source must be executed with the pinned
toolchain before formal acceptance. Export status alone is pending.

Run the optional Lean test with Lean installed. No Millennium Problem solution
is claimed.
