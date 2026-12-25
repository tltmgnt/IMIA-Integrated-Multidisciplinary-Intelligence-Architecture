# Campaign 3 — Yang–Mills Existence and Mass Gap

Status: UNDER REVIEW — EXISTENCE PART PARTIALLY ADVANCED; MASS GAP OPEN

Official target: a nontrivial four-dimensional quantum Yang–Mills theory for every compact simple gauge group, satisfying the required axioms and possessing a positive mass gap.

Official page: https://www.claymath.org/millennium/yang-mills-the-maths-gap/

## New scoped construction and assessment

OpenAI submitted a four-dimensional Wilson-lattice continuum construction in October 2026. The Yang-Mills working group issued a positive assessment under a specified existence criterion on 10 November.

The assessment reports a relativistic quantum field theory constructed from four-dimensional Wilson lattice gauge theory, with fixed-physical-volume ultraviolet control and an extracted common infinite-volume subsequence with component theories. The review checks selected OS-axiom, operator-content, translation-Ward, short-distance, scale, and combined-witness properties.

Sources:
- https://github.com/yang-mills-group/YM
- https://github.com/yang-mills-group/YM/blob/main/submissions/openai-20261028/docs/checks.md
- https://github.com/yang-mills-group/YM/blob/main/docs/assessment-1.pdf
- https://yangmills.qft.org/research/status/

The working group reports a clean rebuild, axiom audit, Comparator checks, and human review of definitions, while also stating that it does not yet fully understand the proof. The assessment does not establish a positive physical mass gap, uniqueness of the infinite-volume limit, regulator universality, or a Wilson-loop area law. Clay still lists the full problem as unsolved.

## Crucial separation of claims

These are different propositions:
1. Existence of a nontrivial continuum theory.
2. Existence of a Poincare-invariant vacuum.
3. Uniqueness of a selected-phase vacuum.
4. Uniqueness of the infinite-volume limit across subsequences.
5. A positive spectral threshold for all non-vacuum physical states.
6. Confinement or an area law.

A selected unique vacuum does not imply a positive gap. A finite-volume lattice gap does not imply a uniform continuum gap.

## Highest-value research routes

- Constructive QFT/RG: obtain estimates uniform in regulator removal and scale.
- Reflection positivity/OS reconstruction: verify the physical Hilbert space and positive Hamiltonian after the continuum limit.
- Spectral route: prove the spectrum of H is contained in {0} union [Delta,infinity) for some Delta greater than zero on gauge-invariant physical states.
- Correlation route: establish exponential clustering with constants uniform across continuum and thermodynamic limits, and justify equivalence to a spectral gap.
- Lattice route: derive uniform strong-coupling or mixing estimates that survive continuum scaling.
- Adversarial route: test hidden phases, subsequence dependence, arbitrarily low excitations, and dependence on the selected component theory.

## Proof obligations

- Reproduce the exact pinned Lean source and all working-group checks.
- Compare the formal theorem and combined witness to the Jaffe-Witten target.
- Audit the order of UV, infinite-volume, and subsequence limits.
- Verify that the selected observable family identifies the intended Yang-Mills theory.
- Prove a positive mass gap on the same constructed theory; do not borrow a gap from a different lattice model, dimension, compactification, or phase.

The existence construction is a significant scoped development. It does not solve the full Millennium problem without the positive physical mass gap.


## Updated status determination — 25 December 2026

**Disposition: SCOPED CONTINUUM EXISTENCE POSITIVELY ASSESSED; POSITIVE PHYSICAL MASS GAP OPEN.**

The 23 December status review reports that the Clay Mathematics Institute still lists the full problem as unsolved. The 10 November working-group assessment positively evaluates a continuum QFT construction under its stated existence criterion, but does not establish a positive physical mass gap, uniqueness of the infinite-volume limit, regulator universality, or a Wilson-loop area law. It also says the working group does not yet fully understand the proof.

Sources:
- https://yangmills.qft.org/research/status/
- https://alexisdpc.github.io/yang-mills/references/assessment-1-2026-11-10.pdf
- https://github.com/yang-mills-group/YM/tree/319ecd5274241200b27bb5b143a59133fd670ea6

The principal research objective is now precise: prove a strictly positive spectral threshold above the vacuum in the gauge-invariant physical Hilbert space of the same continuum theory that satisfies the target axioms. Do not substitute finite-lattice gaps, uniqueness of a selected vacuum, or a different phase/model for this statement.
