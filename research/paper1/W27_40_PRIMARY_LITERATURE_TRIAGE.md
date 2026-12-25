# W27.40 — Primary-literature triage and claim-scope queue

**Status: DISCOVERY REGISTER — NOT A PROOF, NOT A SOURCE-VERIFICATION CERTIFICATE**

This document starts the theorem-level literature pass for the six Millennium campaigns. It separates (1) a bibliographic lead, (2) a source actually retrieved, (3) a theorem passage reviewed with its hypotheses, and (4) an inference independently reconstructed. A citation alone never advances a proof obligation.

## Acceptance protocol

A source may be marked `REVIEWED_CLAIM_SCOPED` only after the actual source text has been retrieved and a reviewer records:
- stable bibliographic identity and version;
- exact theorem/proposition/definition and page locator;
- complete hypotheses, domain, normalization, and quantifiers;
- the exact conclusion licensed;
- what the result does not establish;
- a local artifact path and SHA-256 when bytes are archived;
- a separate derivation showing how the result is used in the candidate argument.

No finite computation, CI result, symbolic test suite, or numerical experiment is accepted as proof evidence for an unrestricted claim. The source review itself is not independent mathematical reproduction.

## Six-problem triage

| Campaign | Literature lead / known result to inspect | Intended role | Critical scope boundary | Current state |
|---|---|---|---|---|
| Riemann Hypothesis | Riemann, *Über die Anzahl der Primzahlen unter einer gegebenen Grösse* (1859); Hadamard, *Étude sur les propriétés des fonctions entières…* (1893). | Historical analytic continuation/functional-equation and entire-function framework; identify exact primary passages and modern normalization. | Functional equation, xi symmetry, Hadamard product, zero counts, or verified initial zeros do not imply every nontrivial zero has real part 1/2. | **BIBLIOGRAPHIC LEADS ONLY**; exact source text and theorem locators not yet reviewed in this cycle. |
| P versus NP | S. A. Cook, “The Complexity of Theorem-Proving Procedures,” *STOC* (1971); R. M. Karp, “Reducibility Among Combinatorial Problems” (1972). | Establish the SAT completeness/reduction framework and the exact uniform polynomial-time implication. | NP-completeness is a classification/reduction result, not a proof of P≠NP or P=NP. Model, encoding, and uniformity must be explicit. | **BIBLIOGRAPHIC LEADS ONLY**; exact source text and theorem locators not yet reviewed in this cycle. |
| Navier–Stokes | J. Leray, “Sur le mouvement d'un liquide visqueux emplissant l'espace,” *Acta Mathematica* 63 (1934), 193–248; Caffarelli–Kohn–Nirenberg (1982) partial regularity. | Inspect global weak-solution construction and the precise partial-regularity theorem. | Weak existence and partial regularity do not establish global smoothness/uniqueness for every official 3D datum; distinguish forced/unforced and Euclidean/periodic alternatives. | **BIBLIOGRAPHIC LEADS ONLY**; exact source text and theorem locators not yet reviewed in this cycle. |
| Yang–Mills mass gap | K. Osterwalder and R. Schrader, “Axioms for Euclidean Green's Functions” (1973) and “Axioms for Euclidean Green's Functions. II” (1975). | Inspect Euclidean reconstruction/axiomatic framework as a possible component of a continuum construction. | Reconstruction axioms do not construct the required non-trivial 4D Yang–Mills theory for every compact simple gauge group and do not prove a positive mass gap. | **BIBLIOGRAPHIC LEADS ONLY**; exact source text and theorem locators not yet reviewed in this cycle. |
| Birch–Swinnerton-Dyer | B. H. Gross and D. B. Zagier, “Heegner Points and Derivatives of L-Series,” *Inventiones Mathematicae* 84 (1986); J. Coates and A. Wiles (1977). | Inspect exact rank-one/Heegner-point and conditional arithmetic results, including hypotheses and L-series normalization. | Rank 0/1 or other conditional/special-family results do not prove the unrestricted rank equality and refined leading-coefficient formula for every elliptic curve over Q. | **BIBLIOGRAPHIC LEADS ONLY**; exact source text and theorem locators not yet reviewed in this cycle. |
| Hodge conjecture | Lefschetz theorem on (1,1)-classes; P. Deligne, “The Hodge Conjecture” (official CMI essay, 2006) as a statement and exposition source. | Inspect the codimension-one theorem and its exact integral/rational coefficient formulation. | The codimension-one case does not establish higher-codimension rational Hodge classes on arbitrary smooth projective complex varieties. Deligne's CMI essay is not itself the original primary source for Lefschetz's theorem. | **EXPOSITORY LEAD**; exact classical primary source and theorem locator not yet reviewed in this cycle. |

## Source discovery references

These are discovery pointers, not yet promoted source records:
- Cook 1971 and Karp 1972 bibliographic entries: https://dl.acm.org/doi/10.1145/800157.805047 and https://doi.org/10.1007/978-1-4684-2001-2_9
- Leray 1934 bibliographic record: https://doi.org/10.1007/BF025477 fash
- Osterwalder–Schrader 1973: https://doi.org/10.1007/BF01645738
- Osterwalder–Schrader 1975: https://doi.org/10.1007/BF016089 br
- Gross–Zagier 1986: https://doi.org/10.1007/BF01388809
- CMI/AMS official statement monograph: https://www.claymath.org/library/monographs/MPPc.pdf

**URL hygiene:** DOI strings above are identifiers for discovery. Resolve each identifier and verify the actual landing page and bibliographic metadata before marking a source retrieved. The Leray and Osterwalder–Schrader URL strings above are intentionally not treated as verified links; correct and verify them during retrieval rather than copying a malformed locator into a source register.

## Next required work

1. Retrieve original/authoritative full texts for each lead.
2. Confirm metadata and exact theorem locators against the source itself.
3. Map only established intermediate results into the corresponding machine-readable obligation ledger.
4. Leave a lead as unresolved if the full text or exact claim cannot be verified.
5. Request a genuinely independent reconstruction for any mapped inference; do not count this repository's CI as that reconstruction.

**Global status remains:** no Millennium solution or unrestricted proof is claimed; independent mathematical reproduction receipts remain absent; `bounded_runs_accepted_as_proof=false` remains mandatory.
