# B3: Jordan quiver with dim(V)=2 and dim(W)=2

## Scope

B3 adds exact rational fixture checks for the Jordan quiver with
\(\dim V=2\) and \(\dim W=2\). It is a finite-dimensional matrix
benchmark, not a general Nakajima-variety constructor.

## Representation data

The maps are
\[
X,Y\in\operatorname{End}(V),\quad I:W\to V,\quad J:V\to W,
\]
represented by four \(2\times2\) matrices over \(\mathbb Q\). The
moment-map equation is
\[
[X,Y]+IJ=0_{2\times2}.
\]

Generated-by-framing stability means the smallest subspace containing
\(\operatorname{Im}(I)\) and invariant under both \(X\) and \(Y\)
is all of \(V\). In dimension two, this is equivalent to the columns of
\(I\), \(XI\), and \(YI\) collectively spanning \(\mathbb Q^2\).
The implementation tests this by checking whether at least one pair of
these exact rational columns has nonzero determinant.

## Gauge action

For \(G\in GL(V)=GL(2,\mathbb Q)\), with the framing space \(W\)
held fixed, the action is
\[
X\mapsto GXG^{-1},\quad Y\mapsto GYG^{-1},\quad
I\mapsto GI,\quad J\mapsto JG^{-1}.
\]
Consequently the moment-map matrix transforms by conjugation:
\[
\mu(G\cdot(X,Y,I,J))=G\,\mu(X,Y,I,J)\,G^{-1}.
\]
The tests include covariance on an off-shell (nonzero moment-map) fixture,
not only preservation of zero. Singular gauge matrices are rejected.

## Executable contract

- Exact rational entries only; floats and booleans are rejected.
- All four maps are shape-checked as \(2\times2\).
- All four entries of the matrix moment map are checked exactly.
- Stability is checked using the span of the columns of \(I\), \(XI\),
  and \(YI\).
- Gauge transformations use exact rational inversion.
- Evidence records carry deterministic SHA-256 digests.
- Outputs are COMPUTATIONALLY_SUPPORTED or REJECTED, never proof claims.

## Limits and interpretation

The benchmark checks supplied rational representations only. It does not
compute the full geometric quotient, prove smoothness, establish a global
variety identification, or prove a theorem about general dimension vectors.
The bounded tests are software evidence for the stated finite-dimensional
contracts only. Independent mathematical review remains required.
