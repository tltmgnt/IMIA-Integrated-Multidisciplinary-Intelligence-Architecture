# EQ-01-L2: coordinate-to-operator estimate

## Claim and hypotheses

Let (V=\mathbb R^d) with its Euclidean norm and standard orthonormal basis
(e_1,\ldots,e_d), let (F) be a real normed vector space, and let
(T:V^m\to F) be a continuous (m)-linear map. Define
[
 M=\max_{(i_1,\ldots,i_m)\in\{1,\ldots,d\}^m}
   \|T(e_{i_1},\ldots,e_{i_m})\|.
]
For (m=0), interpret the tuple set as a singleton and the empty product as
one. Then
[
 \|T\|_{\mathrm{op}}\le d^{m/2}M.
]
The estimate is for each fixed finite (d,m). It does not assert a constant
uniform in (m).

## Proof

Take arbitrary (v_1,\ldots,v_m\in V) with
\(\|v_k\|_2\le1\). Write
\(v_k=\sum_{j=1}^d(v_k)_j e_j\). Multilinearity gives the finite expansion
[
 T(v_1,\ldots,v_m)=
 \sum_{i_1=1}^d\cdots\sum_{i_m=1}^d
 \left(\prod_{k=1}^m(v_k)_{i_k}\right)
 T(e_{i_1},\ldots,e_{i_m}).
]
By the triangle inequality and the definition of (M),
[
 \|T(v_1,\ldots,v_m)\|
 \le M\sum_{i_1,\ldots,i_m}
       \prod_{k=1}^m |(v_k)_{i_k}|
 =M\prod_{k=1}^m\sum_{j=1}^d|(v_k)_j|.
]
Cauchy--Schwarz in each coordinate sum yields
[
 \sum_{j=1}^d|(v_k)_j|
 \le\left(\sum_{j=1}^d1^2\right)^{1/2}
      \left(\sum_{j=1}^d|(v_k)_j|^2\right)^{1/2}
 =\sqrt d\,\|v_k\|_2\le\sqrt d.
]
Consequently every tuple of unit-ball vectors satisfies
\(\|T(v_1,\ldots,v_m)\|\le M d^{m/2}\). Taking the supremum over
such tuples gives the claimed operator-norm estimate.

## Application to EQ-01

For initial velocity, use (d=3), giving (3^{m/2}M). For the forcing
space-time domain (\mathbb R^3\times\mathbb R\), use the Euclidean product
dimension (d=4), giving (4^{m/2}M). The bound applies to an (m)-linear
map once its ordered coordinate evaluations are identified with the
coordinate derivatives in the target statement.

That last identification is a separate EQ01-L3 obligation: smoothness and
mixed-partial symmetry, with the exact conventions of the frozen comparator,
must be checked. This proof does not settle the half-space boundary issue in
EQ01-L4 and does not replace a within-domain derivative by an unrestricted
derivative.

## Formalization boundary

This document is a mathematical derivation, not a Lean proof. No new Lean
lemma is claimed by this increment. Formalization must still encode the finite
basis expansion, the finite-sum factorization, the Cauchy--Schwarz estimate,
and the operator-norm supremum characterization in the repository's pinned
Mathlib/toolchain. The audit therefore records the derivation as specified
while keeping EQ01-L2 unformalized and TECT-X BLOCKED.
