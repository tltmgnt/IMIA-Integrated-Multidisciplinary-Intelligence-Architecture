# B6 — Cross-benchmark gauge-action metamorphic checks

## Purpose

B6 adds a shared metamorphic test layer across the existing exact-rational
Jordan-quiver fixtures B2–B5. It tests the group-action laws and the covariance
of the *full matrix* moment map, rather than adding another dimension-vector
fixture.

## Properties tested

For each supported benchmark representation:

1. **Composition:** applying gauge matrices (G_1) and then (G_2) agrees
   exactly with applying (G_2G_1).
2. **Inverse:** applying (G) and then (G^{-1}) recovers the original exact
   representation.
3. **On-shell invariance:** moment-map zero status and generated-by-framing
   stability are preserved by invertible changes of basis in (V).
4. **Off-shell covariance:** even when the moment map is nonzero,
   (mu(G\cdot z)=G\mu(z)G^{-1}) is checked as an exact matrix identity.
5. **Evidence distinction:** raw-input evidence changes under a nontrivial
   gauge transformation. B6 explicitly does not mistake an input hash or
   serialized input record for a gauge-invariant semantic identifier.

## Scope and assurance boundary

B6 exercises fixed exact-rational fixtures for B2 (dim V=2, dim W=1),
B3 (2,2), B4 (3,1), and B5 (3,2). It is a software metamorphic regression
suite, not an independent implementation of the mathematics and not a proof
of a global quotient theorem, smoothness, or any general Nakajima result.
The finite fixtures do not establish correctness for all rational or complex
representations. CI success means only that the declared tests ran and passed.

Independent mathematical review remains a separate acceptance gate.
