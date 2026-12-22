# Official Millennium Statement Audit — Source-Bound Baseline

**Prepared:** 2026-12-21  
**Scope:** The six Millennium Prize Problems other than the solved Poincaré conjecture.  
**Source authority:** Clay Mathematics Institute (CMI), including its linked official problem descriptions.

## Why this report exists

The six-problem registry previously left all source slots empty. This report records the primary CMI problem pages and the official technical descriptions linked from those pages. It also records the mathematical target at a concise paraphrase level so subsequent manuscript and Lean reviews have a source-bound target.

This is a source map and scope audit, **not a proof**, not a claim that any proposed proof has been validated, and not a replacement for byte-level artifact ingestion. No PDF bytes or SHA-256 digests are asserted here.

## Official-source register

| Stable ID | Official CMI problem page | Official technical description | Author | CMI page label observed |
|---|---|---|---|---|
| `riemann-hypothesis` | https://www.claymath.org/millennium/riemann-hypothesis/ | https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf | E. Bombieri | Active |
| `navier-stokes` | https://www.claymath.org/millennium/Navier-Stokes-Equation/ | https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf | Charles L. Fefferman | Active |
| `yang-mills-mass-gap` | https://www.claymath.org/millennium/yang-mills-the-maths-gap/ | https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf | Arthur Jaffe and Edward Witten | Unsolved |
| `hodge-conjecture` | https://www.claymath.org/millennium/hodge-conjecture/ | https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf | Pierre Deligne | Unsolved |
| `birch-swinnerton-dyer` | https://www.claymath.org/millennium/birch-and-swinnerton-dyer-conjecture/ | https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf | Andrew Wiles | Unsolved |
| `p-vs-np` | https://www.claymath.org/millennium/p-vs-np/ | https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf | Stephen Cook | Unsolved |

The CMI index lists these six as Active or Unsolved and lists the Poincaré conjecture separately as Solved. CMI's 4 December 2026 update says it is monitoring the Riemann Hypothesis proof announcement while the work toward rigorous human understanding continues. CMI's 11 September 2026 Navier–Stokes statement describes the announced resolution as apparently settled and calls for analysis and interrogation. Neither statement is a prize award or CMI acceptance.

## Mathematical target summaries

### Riemann Hypothesis

For the meromorphic continuation of the Riemann zeta function, every nontrivial zero must lie on the critical line, i.e. have real part one half. The trivial zeros are not the target. The source's functional equation and analytic continuation are part of the surrounding setup, not substitutes for the zero-location theorem.

**Core proof obligation:** establish the universal zero-location assertion for every nontrivial zero, not merely a finite verification, density-one statement, or generalized hypothesis for a different family.

### Navier–Stokes existence and smoothness

The official Fefferman description formulates four acceptable alternatives (A)–(D): global smooth existence for unforced flow on Euclidean three-space or the periodic three-torus, or breakdown for an admissible smooth divergence-free initial velocity and smooth forcing on the corresponding domain. The exact admissibility, decay/periodicity, smoothness, and bounded-energy conditions are specified in the PDF.

**Core proof obligation:** prove at least one complete official alternative with all quantifiers and function-space/forcing conditions intact. A forced construction does not automatically establish an unforced alternative; Euclidean and periodic settings are distinct.

### Yang–Mills existence and mass gap

For every compact simple gauge group, construct a nontrivial four-dimensional quantum Yang–Mills theory on Euclidean four-space with a mathematically complete axiomatic foundation at least as strong as the stated Wightman/Osterwalder–Schrader requirements, and establish a strictly positive spectral gap above the vacuum.

**Core proof obligation:** both construction/existence and a positive mass gap are required. A construction without the gap, a lattice approximation without a justified infinite-volume continuum limit, or a model in lower dimension is not the full target.

### Hodge Conjecture

For every smooth projective complex algebraic variety, every rational cohomology class of Hodge type (p,p) must be a rational linear combination of cohomology classes of algebraic cycles of codimension p.

**Core proof obligation:** prove the universal assertion for all dimensions and codimensions under the official hypotheses. Known special cases, integral variants, and results for restricted classes of varieties do not alone establish the full rational conjecture.

### Birch and Swinnerton-Dyer

For every elliptic curve over the rationals, the order of vanishing of its Hasse–Weil L-function at s=1 equals the Mordell–Weil rank of the rational points. Wiles's official description separately records the stronger refined leading-coefficient formula; the rank/order-of-vanishing statement is the core formulation stated as the Millennium problem there.

**Core proof obligation:** universal rank equality, not only analytic rank 0 or 1, selected curve families, or function-field analogues. The refined leading coefficient formula and finiteness of the Tate–Shafarevich group must be tracked as distinct obligations rather than silently conflated with the rank equality.

### P versus NP

Determine whether every language accepted by a nondeterministic polynomial-time Turing machine is also accepted by a deterministic polynomial-time Turing machine; equivalently, decide whether P = NP.

**Core proof obligation:** a proof of P = NP or P ≠ NP in the standard model, with all input sizes and language instances covered. Empirical performance, lower bounds for restricted circuit models, or exponential behavior on selected algorithms do not settle the general question.

## Cross-problem scope hazards

1. **Quantifier weakening:** replacing "for every" object with a family, sequence, density-one subset, or finite test set.
2. **Hypothesis drift:** adding smoothness, smallness, regularity, forcing, dimension, rank, or model assumptions absent from the official statement.
3. **Target substitution:** proving a related conjecture, conditional theorem, generalized statement, or stronger-looking but non-equivalent variant.
4. **Limit interchange:** claiming a continuum/infinite-volume/global result from finite truncations without a justified convergence theorem.
5. **Formalization mismatch:** compiling a Lean theorem whose proposition does not faithfully encode the official target.
6. **Evidence inflation:** treating a preprint announcement, automated compile, numerical verification, or model-generated argument as independent mathematical acceptance.

## Required next actions for each problem

1. Ingest the official PDF bytes into the content-addressed artifact store; record SHA-256, retrieval time, source URL, and exact artifact version.
2. Have a human reviewer transcribe the formal statement and its hypotheses from the official PDF. Preserve page/section anchors.
3. Identify each claimed manuscript by immutable version/commit and hash; extract theorem declarations and dependency chain.
4. Identify the exact Lean declaration and imported axioms; pin the Lean/Mathlib toolchain and hash the source tree.
5. Compare official, manuscript, and Lean statements. Do not use whitespace-only structural equality as semantic equivalence.
6. Generate proof obligations from the exact statement; classify each as proved, conditional, open, contradicted, or not formalized.
7. Run trusted Lean checks, dependency audits, adversarial review, and independent reproduction.
8. Keep claim promotion disabled until independent experts establish correctness and the proof is accepted under CMI's published rules.

## CMI prize process

CMI's published rules require a complete solution to the official problem, publication in a qualifying outlet, at least two years after publication, and general acceptance in the global mathematics community. CMI alone controls prize decisions. Formal verification is valuable evidence, but it does not waive these requirements.

## Current disposition

- Official problem pages and linked technical-description URLs have been identified for all six targets.
- The target summaries above are research-oriented paraphrases, not verbatim transcriptions.
- No source PDF has yet been ingested and hashed by this report.
- No manuscript-to-official or Lean-to-official semantic equivalence is established here.
- No Millennium solution is declared by this report.
