# B5: Jordan quiver with dim(V)=3 and dim(W)=2

## Scope

B5 adds exact rational fixture checks for the Jordan quiver with
\(\dim V=3\) and \(\dim W=2\). It is a finite-dimensional benchmark,
not a geometric quotient constructor or a proof of general Nakajima results.

## Representation and moment map

\[
X,Y\in\operatorname{End}(V),\quad I:W\to V,\quad J:V\to W,
\]
with matrices \(X,Y\in\operatorname{Mat}_{3\times3}\),
\(I\in\operatorname{Mat}_{3\times2}\), and
\(J\in\operatorname{Mat}_{2\times3}\). The moment map is
\[
[X,Y]+IJ=0_{3\times3}.
\]

## Stability and gauge action

Stability means the smallest subspace containing \(\operatorname{Im}(I)\)
and invariant under both \(X\) and \(Y\) is all of \(V\). The
implementation computes the exact invariant-subspace closure by adjoining
images under X and Y until rank stabilizes.

For \(G\in GL(V)=GL(3,\mathbb Q)\), with W fixed:
\[
X\mapsto GXG^{-1},\quad Y\mapsto GYG^{-1},\quad
I\mapsto GI,\quad J\mapsto JG^{-1}.
\]
Thus \(\mu(G\cdot z)=G\mu(z)G^{-1}\). Tests include off-shell covariance.

## Executable contract

- Exact rational matrix entries; floats and booleans are rejected.
- All map dimensions are validated.
- The complete 3x3 moment-map matrix is checked exactly.
- Stability uses exact rational invariant-subspace closure.
- Gauge inversion uses exact rational Gauss-Jordan elimination.
- Evidence records include deterministic SHA-256 digests.
- Outputs are COMPUTATIONALLY_SUPPORTED or REJECTED, never proof claims.

## Limits

Only supplied rational fixtures at (3,2) are checked. No global quotient,
smoothness, global variety identification, or general theorem is established.
Independent mathematical review remains a separate acceptance requirement.
