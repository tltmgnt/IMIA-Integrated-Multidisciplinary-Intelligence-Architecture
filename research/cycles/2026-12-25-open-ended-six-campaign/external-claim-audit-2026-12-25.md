# External mathematical-claim audit — 25 December 2026

**Cycle:** `imia-six-campaign-open-ended-2026-12-25`  
**Purpose:** distinguish published theorem claims, formal proof artifacts, independent machine checks, human mathematical review, and the exact Clay target.  
**IMIA disposition:** external claims are evidence to investigate, not results independently reproduced by this cycle.

## Executive finding

The initial cycle dossier is no longer an adequate description of the research landscape. Public artifacts now include formal proofs or substantial special-case claims for RH, Navier–Stokes, BSD, CM abelian varieties, and VP/VNP, alongside an externally assessed Yang–Mills continuum construction. Their assurance levels and scopes differ materially.

CMI's 23 December update describes the RH and BSD announcements as requiring a long process of rigorous human understanding; it describes the Navier–Stokes announcement as an apparent settlement under ongoing scrutiny. It emphasizes that the prize rules still require correctness and broad acceptance through understanding. This update is not a prize award or final CMI acceptance decision.

Primary status source: https://www.claymath.org/year_type/2026/

## Campaign-by-campaign audit

### 1. Riemann Hypothesis — formally verified public proof

**Pinned artifacts**
- `lsernau/grh-lean` commit `72fead102f663d5c7a407964a13dc0cf9d977207`
- Compact edition: `grh-compact/`; Lean v4.35.0; Mathlib commit `56a005855ea17e0b0958f73ec801ae140b0a1679`
- Five theorem statements in `grh-compact/src/Statements.lean`; proofs in `grh-compact/src/Main.lean`.
- Waterloo verification page: https://www.math.uwaterloo.ca/~mrubinst/alpoge_claude_grh/
- Lean FRO / Mathlib Initiative statement: https://leanprover-community.github.io/blog/posts/riemann-hypothesis/

**Observed scope and checks**
- The compact repository states that its first theorem is Mathlib's `RiemannHypothesis`; four additional theorems cover the zeta zero-line statement and Dirichlet L-function nonvanishing/zero-line results.
- The project README reports that all source files compile without `sorry`, Lean kernel replay succeeds, and the five theorems use only `propext`, `Classical.choice`, and `Quot.sound`.
- Waterloo's 26 November report says the compact edition's 794 modules compiled; kernel replay and Comparator's paranoid mode matched the challenge statements and passed six checkers.
- The Lean FRO / Mathlib Initiative's 21 November statement certifies the theorem statement, compilation, theorem-statement comparison, and formal proof validity.
- The original 17-million-line development and the shortened proof have public formal verification. A human-readable reconstruction remains a work in progress; the compact repository itself says no mathematician has read it through and no accompanying paper is supplied.

**IMIA disposition**
`FORMALLY_VERIFIED_PUBLIC_PROOF_CLAIM_STRONG_MACHINE_ASSURANCE_HUMAN_EXPOSITION_ONGOING`.

The earlier completed-ξ symmetry note remains a valid auxiliary theorem, but it is not the current frontier. IMIA has not itself rebuilt or independently replayed this repository in the present cycle. The next useful work is mathematical reconstruction, source-to-literature dependency audit, and exact theorem/axiom replay—not pretending that a finite computation could now decide RH.

### 2. Navier–Stokes — public proof and Lean formalization of alternatives C and D

**Pinned artifacts**
- `openai/NavierStokesAndEuler` commit `f9e8bc5b38b6e212696e8a30e3e91517af887bbd`
- Paper: https://cdn.openai.com/pdf/32d9f210-8b73-45e0-91bc-82a30aef8a9a/navier-stokes.pdf
- Lean entry point: `NavierStokes/ComparatorSolution.lean`
- Independent reference challenge: `ComparatorChallenges/NavierStokes.lean`, config `ComparatorChallenges/NavierStokes.json`

**Observed scope and checks**
- Paper Theorem 1.1 constructs, for every positive viscosity, a smooth compactly supported force and zero initial velocity on ℝ³, with a smooth solution before the singular time, uniformly bounded kinetic energy, and unbounded L∞ velocity; it asserts Fefferman alternative C. Compact support yields the periodic alternative D.
- The public Lean solution exposes exact C/D theorem names and calls proof adapters in `ComparatorBridge`. The project `formalization.yaml` reports `sorry_count: 0`, the three standard Lean axioms, and labels review as self-assessed.
- The challenge file has intentional `sorry` placeholders because it is a comparator reference specification; these are not imported by the proof root. The actual solution module is separate.
- The repository provides Comparator instructions, but IMIA did not execute that external Comparator build in this cycle.

**IMIA disposition**
`FORMALIZED_PUBLIC_PROOF_CLAIM_PENDING_IMIA_CLEAN_ROOM_REPLAY_AND_SPECIALIST_REVIEW`.

The theorem concerns forced breakdown for some admissible smooth data, not blow-up for every unforced datum. Highest-value audit tasks are the all-order estimates, stress cancellation, smooth extension of the residual force through the singular time, localization, and uniqueness exclusion for the same data. The unforced energy identity remains a correct auxiliary result, but is not the main research frontier after this public claim.

### 3. Yang–Mills — continuum existence positively assessed; mass gap open

**Pinned artifacts**
- Working-group repository baseline previously recorded in the evidence manifest: `yang-mills-group/YM` commit `319ecd5274241200b27bb5b143a59133fd670ea6`
- October submission repository: `yang-mills-group/OpenAI-YM-20261028` commit `3456e5e75cf8d4cd558955a5c7638fba2d68f464`
- 10 November assessment: https://alexisdpc.github.io/yang-mills/references/assessment-1-2026-11-10.pdf
- Status update dated 23 December: https://yangmills.qft.org/research/status/

**Observed scope and checks**
- The working group positively assessed a scoped construction of a relativistic QFT from four-dimensional Wilson lattice gauge theory under its stated existence criterion.
- The assessment describes fixed-physical-volume UV limits, subsequential infinite-volume limits, and component theories satisfying the specified axioms.
- The assessment does not prove uniqueness of the infinite-volume limit or a positive physical mass gap. The 23 December status report explicitly says the Clay problem remains unsolved and the positive physical mass gap remains open; it also notes that the working group does not yet fully understand the proof.

**IMIA disposition**
`SCOPED_CONTINUUM_EXISTENCE_POSITIVELY_ASSESSED_MASS_GAP_OPEN`.

The finite-lattice partition-function positivity note is only a regulator-level auxiliary result. The critical next theorem is a strictly positive spectral threshold above the vacuum in the gauge-invariant physical Hilbert space of the same constructed continuum theory, with the exact target's group and short-distance requirements.

### 4. Hodge Conjecture — CM abelian-variety special case

**Pinned artifacts**
- `openai/math` commit `25d68c071b4859f800ddbe07a3d51f37830104d2`
- Manuscript: `preprints/The-rational-Hodge-conjecture-for-CM-abelian-varieties-October-6-2026/paper.pdf`
- Formalization scope: `lean/docs/032.md`
- Comparator reference: `lean/ComparatorChallenges/HodgeConjectureCMAbelianVarieties/Challenge.lean`
- Solution: `lean/ComparatorChallenges/HodgeConjectureCMAbelianVarieties/Solution.lean`
- Independent mathematical context: James S. Milne, 20 December 2026, https://jmilne.org/math/xnotes/HTS.pdf
- Code/statement review with caveats: https://www.lee-miller.com/code/openai-math-verification/report/REPORT.md.html

**Observed scope and checks**
- The claimed theorem is the rational Hodge conjecture for complex abelian varieties with CM, in every dimension and codimension. This is a substantial special case, not the conjecture for every smooth projective complex variety.
- The Lean scope guide states the CM hypothesis on geometric rational H¹: a finite direct sum of rank-one spaces over CM number fields whose diagonal action preserves the holomorphic Hodge filtration under rational-to-de Rham comparison.
- The Comparator challenge is based on the external HodgeConjecture project; the solution module is a wrapper importing OpenAI's main submission. IMIA did not independently build or replay this proof.
- Milne's report treats the result as an important theorem and explains its mathematical context and consequences. A separate code/statement audit reports fidelity with caveats, including no construction of an object satisfying all the formal hypotheses in the reviewed trees and a solver-authored namespace alignment in the challenge lineage.
- Three other Hodge-related OpenAI manuscripts were withdrawn after a sign error; those withdrawals do not include the CM abelian-variety theorem and must not be conflated with it.

**IMIA disposition**
`CM_ABELIAN_VARIETY_SPECIAL_CASE_SUPPORTED_BY_MANUSCRIPT_AND_HUMAN_MATHEMATICAL_CONTEXT_GENERAL_HODGE_TARGET_OPEN`.

The Lefschetz (1,1) note remains a valid classical foothold. The highest-value work is to understand the CM proof's cycle construction, compare the prose and Lean hypotheses exactly, and determine whether any extension beyond CM abelian varieties is actually established.

### 5. Birch and Swinnerton-Dyer — weak rank equality formally replayed

**Pinned artifacts**
- `openai/math` commit `25d68c071b4859f800ddbe07a3d51f37830104d2`
- Proof: `lean/OAI/NumberTheory/BSD/WeakBSD.lean`
- Rank assembly: `lean/OAI/NumberTheory/BSD.lean` and `lean/OAI/NumberTheory/BSD/RADCOM.lean`
- Challenge: `lean/ComparatorChallenges/BSD.lean`; config `lean/ComparatorChallenges/BSD.json`
- Independent checker report by Andrew Sutherland (MIT), updated 24 December: https://math.mit.edu/~drew/openai-bsd/index.html
- CMI update: https://www.claymath.org/year_type/2026/

**Observed scope and checks**
- The main theorem claims, for every elliptic curve over ℚ, equality of Mordell–Weil rank and analytic order of vanishing at s=1 for the stated meromorphic continuation of the L-series.
- The proof module derives the public theorem from `OAI.NumberTheory.BSD.RADCOM.main`; the latter packages upper and lower rank bounds and existence/uniqueness of the relevant L-function.
- The reference challenge contains `sorry` as a specification placeholder; the actual solution is in `WeakBSD.lean`.
- Sutherland reports 48/48 checks passed across six challenges, including BSD, with eight checks per challenge using Comparator, two statement comparisons, and four kernels. The 48 checks were repeated on 24 December on fresh isolated machines in different AWS zones, with the same exports and challenge bytes.
- The paper explicitly leaves the refined leading coefficient undetermined in general. Formal acceptance is not a human-readable proof or Clay prize decision.

**IMIA disposition**
`WEAK_BSD_RANK_EQUALITY_EXTERNALLY_REPLAYED_48_OF_48_HUMAN_UNDERSTANDING_ONGOING_REFINED_FORMULA_OPEN`.

This is substantially stronger than the previously registered analytic-rank-zero/one auxiliary theorem. IMIA has not independently reproduced the external build/check protocol. Next work should reconstruct both inequalities, audit the `RADCOM` dependency chain and L-series normalization, and keep the refined formula separate.

### 6. P versus NP — arithmetic VP/VNP progress is not Boolean P/NP

**Pinned artifacts**
- `openai/math` commit `25d68c071b4859f800ddbe07a3d51f37830104d2`
- November 24 scope: `lean/docs/379.md`
- Formal theorem: `lean/OAI/Computability/VPVNP/Separation.lean`
- Manuscript: `preprints/Paths-trees-and-grids-separate-Valiants-hierarchy-November-24-2026/paper.pdf`
- Complexity-community discussion: https://blog.computationalcomplexity.org/2026/

**Observed scope and checks**
- The November 24 manuscript and Lean scope claim strict separations in Valiant's arithmetic hierarchy over every field, including VP ⊊ VNP. The formal scope defines the arithmetic classes and proves exact circuit lower bounds in that model.
- The formalization guide explicitly distinguishes exact circuit lower bounds from stronger border-complexity quantitative bounds that remain unformalized.
- This is algebraic circuit complexity, not the Boolean/Turing-machine P versus NP problem. No transfer theorem from VP ≠ VNP to P ≠ NP is known or established by these sources.
- Complexity theorist Lance Fortnow describes VP ≠ VNP as a major separation while explicitly saying it does not settle P versus NP.

**IMIA disposition**
`ARITHMETIC_VP_VNP_SEPARATION_FORMALIZED_BOOLEAN_P_NP_OPEN`.

The earlier Cook–Levin equivalence remains correct. The useful new direction is to understand which lower-bound techniques survive the translation to Boolean circuits and which model differences block transfer; do not label the algebraic theorem a P-versus-NP result.

## Cross-campaign consequence

The research program should no longer treat the six campaigns as six equally open targets:
- RH and BSD now have major formal proof claims with unusually strong independent machine assurance; the key open work is human reconstruction, mathematical dependency review, and the remaining BSD refined formula.
- Navier–Stokes has a formalized public C/D construction requiring exact clean-room replay and PDE specialist scrutiny.
- Yang–Mills has an externally assessed continuum-existence advance, but the physical mass gap remains the central open target.
- Hodge has a substantial CM abelian-variety special case, but the general smooth-projective case remains open.
- P versus NP has important arithmetic-complexity advances but no Boolean P/NP resolution.

No IMIA campaign is promoted to accepted or solved by this external audit. IMIA has not independently replayed any of the external Lean repositories in this cycle. External verification reports are catalogued with attribution and exact scope; they are not relabelled as IMIA reproduction receipts.
