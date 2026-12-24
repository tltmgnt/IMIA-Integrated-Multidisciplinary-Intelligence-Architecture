# B4: Jordan quiver with dim(V)=3 and dim(W)=1

## Scope

B4 extends the bounded Jordan-quiver fixture suite to \(\dim V=3\),
\(\dim W=1\). It checks exact rational input fixtures and does not
construct a geometric quotient or prove a general Nakajima-variety theorem.

## Representation and moment map

\[
X,Y\in\operatorname{End}(V),\quad I:W\to V,\quad J:V\to W,
\]
where \(X,Y\) are \(3\times3\), \(I\) is a column, and \(J\) is a row.
The exact equation is
\[
[X,Y]+IJ=0_{3\times3}.
\]

## Positive stability

The stability condition is that the smallest subspace containing
\(\operatorname{Im}(I)\) and invariant under both \(X\) and \(Y\)
equals \(V\). The implementation computes the generated subspace by
iteratively adjoining \(Xv\) and \(Yv\) for every current spanning
vector, using exact rational row reduction, until its rank stabilizes.
This avoids relying on a hard-coded word-length cutoff.

## Gauge action

For \(G\in GL(V)=GL(3,\mathbb Q)\), with \(W\) fixed:
\[
X\mapsto GXG^{-1},\quad Y\mapsto GYG^{-1},\quad
I\mapsto GI,\quad J\mapsto JG^{-1}.
\]
The moment map is covariant:
\[
\mu(G\cdot(X,Y,I,J))=G\mu(X,Y,I,J)G^{-1}.
\]
Tests include an off-shell covariance fixture as well as on-shell
preservation of the moment-map equation and stability.

## Executable contract

- Exact rational entries only; floats and booleans are rejected.
- Matrix and vector dimensions are validated.
- All nine entries of the moment-map matrix are checked exactly.
- Stability is determined by exact invariant-subspace closure.
- Gauge matrices are inverted by exact rational Gauss-Jordan elimination;
  singular matrices are rejected.
- Evidence records carry deterministic SHA-256 digests.
- Outputs are COMPUTATIONALLY_SUPPORTED or REJECTED, never proof claims.

## Limits

B4 covers only supplied rational fixtures with \((\dim V,\dim W)=(3,1)\).
It does not compute the global quotient, prove smoothness, establish a
global variety identification, or prove general Nakajima results.
Independent mathematical review remains a separate acceptance requirement.
