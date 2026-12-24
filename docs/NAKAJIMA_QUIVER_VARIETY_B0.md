# Nakajima quiver varieties: bounded Jordan-quiver benchmark B0

## Purpose and boundary

This document specifies the first executable mathematical benchmark for the
IMIA–ResearchOS publication. It implements exact checks for rational fixtures
in the one-vertex, one-loop Jordan-quiver case with
\(\dim V=\dim W=1\). It is not a general quiver-variety implementation,
a proof assistant, or a claim of a new theorem.

## Convention

Let \(Q\) be the Jordan quiver and \(\overline Q\) its double. Write
\(X,Y\in\operatorname{End}(V)\), \(I:W\to V\), and \(J:V\to W\).
The moment-map convention is

\[
\mu(X,Y,I,J)=[X,Y]+IJ=0.
\]

Stability is the generated-by-framing condition: the smallest subspace of
\(V\) invariant under the doubled-loop maps and containing
\(\operatorname{Im}(I)\) must equal \(V\).

## Analytic B0 derivation

For \(V=W=\mathbb C\), all maps are scalars. Hence \([X,Y]=0\) and the
moment-map equation is \(IJ=0\). Generated-by-framing stability is
equivalent to \(I\ne0\). Therefore \(J=0\).

The group \(GL(V)=\mathbb C^\times\) acts by
\[
(X,Y,I,J)\longmapsto(X,Y,gI,g^{-1}J).
\]
Since \(I\ne0\), there is a unique gauge normalization \(g=I^{-1}\)
that sets \(I=1\); the moment-map equation then gives \(J=0\).
The remaining coordinates are the unrestricted pair \((X,Y)\). Thus the
stable quotient in this case is isomorphic to \(\mathbb C^2\).

This all-complex-scalars argument is the mathematical derivation. The Python
benchmark uses exact rational fixtures embedded in \(\mathbb C\); finite
software tests do not establish the all-complex statement.

## Executable contract

Module: `imia.quiver_varieties`

- `JordanQuiverB0` stores exact rational scalar maps.
- Floating-point and boolean inputs are rejected.
- `moment_map` computes \([X,Y]+IJ\) exactly.
- `stable` checks the generated-by-framing condition.
- `gauge_transform` applies a nonzero scalar in \(GL(V)\).
- `canonical_coordinates` is available only for stable, moment-map-zero
  inputs.
- `run_jordan_quiver_b0` emits a deterministic JSON-compatible evidence
  record with a SHA-256 content digest.

## Acceptance tests

The B0 test suite covers:
1. exact accepted fixture and quotient coordinates;
2. nonzero moment-map rejection;
3. unstable zero-framing rejection;
4. gauge invariance of the moment-map and stability checks;
5. rejection of zero gauge scalars;
6. fail-closed quotient-coordinate preconditions;
7. rejection of floating-point, non-finite, and boolean inputs;
8. exact rational string parsing; and
9. deterministic evidence digest generation.

## Epistemic classification

A passing fixture is labelled `COMPUTATIONALLY_SUPPORTED`, not
`MATHEMATICALLY_PROVED`. The all-complex B0 derivation is stated separately
and should receive independent mathematical review before the publication
claims it as a reviewed result. No generalization to higher dimensions,
other quivers, or representation-theoretic character formulas is implied.

## Reproduction

Run:

```bash
pip install -e ".[dev]"
pytest tests/test_quiver_varieties_b0.py
ruff check src/imia/quiver_varieties.py tests/test_quiver_varieties_b0.py
```
