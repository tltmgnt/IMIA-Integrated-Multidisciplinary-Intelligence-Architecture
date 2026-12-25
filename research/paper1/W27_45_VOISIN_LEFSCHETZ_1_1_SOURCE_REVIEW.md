# W27.45 — Voisin's claim-scoped review of the Lefschetz (1,1) theorem

**Status:** reviewed expository source for a known special case; not a proof of the unrestricted Hodge conjecture.

## Bibliographic identity

Claire Voisin, “The Hodge Conjecture,” in John Forbes Nash Jr. and Michael Th. Rassias (eds.), *Open Problems in Mathematics*, Springer, 2016, pp. 521–543. DOI: https://doi.org/10.1007/978-3-319-32162-2_17.

The author's hosted full-text PDF was retrieved at https://webusers.imj-prg.fr/~claire.voisin/Articlesweb/voisinhodge.pdf. The publication metadata is independently indexed by Springer/RePEc. The reviewed text is an expository chapter, not the original 1924 Lefschetz publication.

## Exact result reviewed

Voisin, Theorem 2 (Degree 2), printed p. 10:

For a complex projective manifold (X), every integral Hodge class
\[
\alpha\in \operatorname{Hdg}^{2}(X,\mathbb Z)
\]
is an integral linear combination of classes ([D]\in H^2(X,\mathbb Z)) of hypersurfaces (D\subset X).

The proof discussion on printed pp. 10–11 gives the modern argument:
1. The exponential exact sequence yields the first-Chern-class map from holomorphic line bundles to (H^2(X,\mathbb Z)).
2. For compact Kähler (X), the kernel of (H^2(X,\mathbb Z)\to H^2(X,\mathcal O_X)) is exactly the integral ((1,1))-classes, by Hodge decomposition and reality.
3. Thus each integral ((1,1))-class is the first Chern class of a holomorphic line bundle.
4. For projective (X), Serre GAGA identifies holomorphic and algebraic line bundles; a nonzero meromorphic section yields a divisor whose class is the first Chern class.

The chapter's Corollary 2 separately establishes the rational degree-(2n-2) curve-class case using hard Lefschetz (printed pp. 10–11).

## Exact scope and non-implications

- This establishes the codimension-one case, and hence the rational codimension-one case, of the Hodge conjecture.
- The degree-(2n-2) corollary is a separate rational special case.
- Neither result establishes cycle-class surjectivity in arbitrary codimension.
- Do not conflate the rational Hodge conjecture with the generally false integral Hodge conjecture.
- The source's exposition of Lefschetz's original proof is not itself the original primary source; a separate archival review of Lefschetz (1924) remains open.

## Provenance and integrity

- Reviewed source: author-hosted full-text PDF above.
- Exact locator: Theorem 2 and proof discussion, printed pp. 9–11 (PDF pagination differs).
- Publisher record: https://doi.org/10.1007/978-3-319-32162-2_17.
- Register: `research/paper1/source-provenance/hodge-conjecture.json`.
- No local byte-for-byte source archive is committed; SHA-256 and local path remain null.
- No independent mathematical reproduction is claimed.
- No finite or bounded computation is used as proof evidence.

CI can check repository consistency and tests; it cannot certify the unrestricted Hodge conjecture.
