# B1: Jordan quiver with framing dimension two

## Scope

B1 fixes \(\dim V=1\), \(\dim W=2\) over rational fixtures embedded in
\(\mathbb C\). It supplements B0 and does not implement general Nakajima
quiver varieties.

## Equations and stability

Write \(X,Y\in\operatorname{End}(V)\), \(I:W\to V\), and
\(J:V\to W\). In scalar coordinates, use
\[
I=(i_1,i_2),\qquad J=(j_1,j_2)^T.
\]
Since \(V\) is one-dimensional, \([X,Y]=0\), and the moment map is
\[
i_1j_1+i_2j_2=0.
\]
Generated-by-framing stability is equivalent to
\((i_1,i_2)\ne(0,0)\).

The group \(\mathbb C^\times\) acts by
\[
(X,Y,I,J)\mapsto(X,Y,gI,g^{-1}J).
\]
The stable base quotient \((\mathbb C^2\setminus\{0\})/\mathbb C^\times\)
is \(\mathbb P^1\), and the annihilator condition on \(J\) identifies the
fiber with the cotangent fiber. Thus the framing quotient is \(T^*\mathbb P^1\);
the unrestricted \(X,Y\) coordinates give the product with \(\mathbb C^2\).

## Explicit charts

On \(U_0\), where \(i_1\ne0\), normalize \(I=(1,z)\), with
\(z=i_2/i_1\). The moment-map equation gives
\(J=(-zp,p)\), where \(p=i_1j_2\).

On \(U_1\), where \(i_2\ne0\), normalize \(I=(z,1)\), with
\(z=i_1/i_2\). Then \(J=(p,-zp)\), where \(p=i_2j_1\).

On the overlap, \(z_1=1/z_0\) and \(p_1=-z_0^2p_0\), the cotangent
transition law. This chart derivation is the mathematical basis for the
\(T^*\mathbb P^1\) description; the code checks rational points in either
chart and verifies gauge invariance.

## Executable contract

- Exact rational scalars only; floating-point and Boolean values are rejected.
- The moment map and generated-by-framing stability are checked exactly.
- Gauge transformations must be nonzero.
- Canonical chart coordinates are produced only for stable, moment-map-zero
  inputs.
- Evidence records are deterministic and carry SHA-256 content digests.
- The status is COMPUTATIONALLY_SUPPORTED or REJECTED, never a proof claim.

## Tests

The B1 suite checks both affine charts, invalid moment-map data, unstable
framing, gauge invariance, invalid gauge scalars, invalid scalar types,
incorrect vector lengths, precondition enforcement, and deterministic digests.

## Limitations

Finite rational fixtures do not prove the global variety isomorphism. The
global \(T^*\mathbb P^1\) identification follows from the chart construction
and overlap transition, which must be independently reviewed. No theorem
about higher \(\dim V\), higher framing dimensions, or other quivers is
claimed.
