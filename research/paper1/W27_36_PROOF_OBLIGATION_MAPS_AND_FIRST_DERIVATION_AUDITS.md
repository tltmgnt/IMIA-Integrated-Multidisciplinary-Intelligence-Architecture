# W27.36 — Proof-Obligation Maps and First-Derivation Audits

## Status and scope

This document advances the six W27.35 development plans by recording (i) a first exact mathematical reduction or established identity, (ii) the inference it licenses, and (iii) the remaining unrestricted obstruction. These are research maps, not new proofs of any Millennium problem. No bounded computation is used as proof evidence.

## Cross-campaign rule

For each campaign, distinguish:
- **Established input:** a theorem, identity, or definition with stated hypotheses.
- **Licensed conclusion:** exactly what follows from that input.
- **Unclosed bridge:** the missing implication needed for the official target.
- **Failure test:** a concrete way a proposed bridge could fail.

A proof submission must cite the precise source/version for every imported theorem and expand every nontrivial inference. Numerical evidence and finite examples remain diagnostic only.

---

## 1. Riemann Hypothesis

### Exact analytic object
Use the completed zeta function
\[
\xi(s)=\tfrac12 s(s-1)\pi^{-s/2}\Gamma(s/2)\zeta(s),
\]
with analytic continuation understood. Its functional equation is \(\xi(s)=\xi(1-s)\), and its reality symmetry gives \(\xi(\overline{s})=\overline{\xi(s)}\).

### First derivation audit
If \(\rho\) is a zero, these symmetries imply that \(1-\rho\), \(\overline\rho\), and \(1-\overline\rho\) are also zeros, with multiplicity preserved. This yields symmetry of the zero set about the critical line and the real axis. It does **not** imply \(\Re(\rho)=1/2\): a zero off the line is compatible with the symmetry orbit.

### Unclosed bridge
A global positivity, spectral/operator, or equivalent zero-exclusion argument is still required to rule out every off-line zero. Any proposed criterion must be proved equivalent to RH, not merely shown to imply a weaker zero-density or zero-free-region statement.

### Falsification test
Check whether the proposed positivity statement is genuinely global over its full test-function/domain class and whether its proof silently assumes the desired zero location.

---

## 2. P versus NP

### Exact reduction
For a fixed standard encoding of Boolean formulas, SAT is NP-complete under polynomial-time many-one reductions (Cook–Levin). Therefore:
\[
\mathrm{SAT}\in P\;\Longrightarrow\;P=NP.
\]
Conversely, \(P=NP\) implies SAT is in P because SAT is in NP.

### First derivation audit
The equivalence reduces the target to either (a) a deterministic polynomial-time SAT algorithm with a uniform polynomial bound for all input lengths, or (b) a valid lower-bound argument separating P from NP. A family of fast algorithms on restricted formula classes, or a nonuniform circuit result, does not by itself settle the standard uniform Turing-machine statement.

### Unclosed bridge
The candidate must specify the computational model, uniformity, encoding, size measure, and polynomial bound. A lower-bound route must avoid known relativization, natural-proofs, and algebrization barriers in the precise form relevant to its argument; merely discussing a barrier is not a proof.

### Falsification test
Attempt to extract a uniform polynomial-time SAT algorithm from the proposed construction and audit every preprocessing, advice, oracle, and hidden exponential step.

---

## 3. Navier–Stokes existence and smoothness

### Exact identity
For a sufficiently smooth divergence-free solution on the three-dimensional torus, with periodic boundary conditions and no forcing,
\[
\partial_t u+(u\cdot\nabla)u+\nabla p=\nu\Delta u,
\qquad \nabla\cdot u=0,
\]
taking the L² inner product with \(u\), integrating by parts, and using periodicity and incompressibility gives
\[
\tfrac12\frac{d}{dt}\|u(t)\|_{L^2}^2
+\nu\|\nabla u(t)\|_{L^2}^2=0.
\]
Forcing adds the term \(\langle f,u\rangle\) on the right. This identity is conditional on sufficient regularity to justify the operations.

### First derivation audit
The energy identity controls the kinetic energy and the time integral of the squared gradient. It does not directly provide a uniform-in-time bound on a scale-critical or stronger norm sufficient to close the three-dimensional continuation criterion. The nonlinear vortex-stretching mechanism is not eliminated by the L² estimate.

### Unclosed bridge
A global proof needs an a priori estimate that prevents loss of regularity for every admissible smooth divergence-free initial datum, or a valid counterexample meeting the official formulation. The argument must state the domain, forcing convention, initial-data class, and solution concept exactly.

### Falsification test
Track every estimate under the Navier–Stokes scaling. If a purported global control is supercritical, loses derivatives, or depends on an unproved bound for vortex stretching, the bridge remains open.

---

## 4. Yang–Mills existence and mass gap

### Target decomposition
The target is not merely a positive eigenvalue in a finite-volume or regulated model. A complete construction must specify the gauge group and spacetime setting, construct a nontrivial continuum quantum Yang–Mills theory satisfying the required axioms, and establish a strictly positive mass gap in the resulting theory.

### First derivation audit
Separate the logical obligations:
1. Define a regulated theory and observables.
2. Establish estimates uniform in the regulator and volume in the limits required.
3. Construct the continuum limit and prove the required axioms (including the relevant positivity/locality/covariance properties).
4. Establish a positive lower bound for the spectrum above the vacuum in the continuum theory.

A gap at fixed lattice spacing or finite volume licenses only a statement about that regulated model.

### Unclosed bridge
The decisive bridge is uniform control strong enough to survive both the continuum and infinite-volume limits while retaining a nontrivial theory and a strictly positive spectral gap. The order and compatibility of limits must be explicit.

### Falsification test
Search every claimed constant for dependence on lattice spacing, volume, gauge fixing, or truncation. Any dependence that can collapse the lower bound in the required limit invalidates the claimed continuum gap.

---

## 5. Birch–Swinnerton-Dyer

### Exact objects
For an elliptic curve \(E/\mathbb Q\), distinguish the algebraic rank \(r=\operatorname{rank}E(\mathbb Q)\) from the analytic order of vanishing \(r_{an}=\operatorname{ord}_{s=1}L(E,s)\). The conjectural rank assertion is \(r=r_{an}\); the leading-coefficient formula is a separate, stronger assertion involving arithmetic invariants with fixed normalization conventions.

### First derivation audit
A candidate must prove both inequalities needed for rank equality, not infer equality from one divisibility or one direction. It must then separately establish the leading-term formula, including the regulator, real period, Tamagawa factors, torsion contribution, and the appropriate Tate–Shafarevich term under the exact convention used.

### Unclosed bridge
Known theorems in analytic-rank zero or one settings do not automatically extend to arbitrary rank. A proof that assumes finiteness of the Tate–Shafarevich group without proving or explicitly conditioning on it does not establish the full conjecture.

### Falsification test
Audit the rank comparison and leading-term normalization independently. Check that no conditional theorem is promoted to an unconditional statement and that all local factors and period conventions match the frozen statement.

---

## 6. Hodge conjecture

### Exact map
For a smooth projective complex variety \(X\), the cycle-class map sends algebraic cycles of codimension \(p\), with rational coefficients, to rational cohomology classes of Hodge type \((p,p)\):
\[
\mathrm{cl}: CH^p(X)\otimes\mathbb Q
\longrightarrow H^{2p}(X,\mathbb Q)\cap H^{p,p}(X).
\]
The conjecture asserts surjectivity for all such \(X\) and all codimensions \(p\).

### First derivation audit
The Lefschetz \((1,1)\) theorem establishes the divisor/codimension-one case. It is a genuine theorem but does not extend by formal analogy to arbitrary codimension. The rational coefficient is essential; the integral Hodge conjecture is a different and generally false statement.

### Unclosed bridge
The unrestricted target requires algebraic-cycle representatives for every rational Hodge class in every codimension on every smooth projective complex variety. A construction on a special class of varieties or a single codimension does not close this universal quantifier.

### Falsification test
Check the coefficient field, codimension, smoothness/projectivity assumptions, and universality over varieties. Ensure a claimed cycle is algebraic and its cycle class equals the target class, rather than merely having matching numerical invariants.

---

## W27.36 acceptance and next work

- Six campaign sections identify an exact first reduction/identity or theorem boundary.
- Each section separates licensed conclusions from the still-open target implication.
- No section claims a Millennium problem is solved.
- The next substantive submission must select one unclosed bridge, state a precise lemma with all hypotheses, provide a complete derivation, and submit counterexample attempts and source provenance. The lemma should be chosen because it advances the unrestricted target, not because it is easy to verify computationally.
- Independent reproduction remains a separate activity and requires an actual independent reconstruction; CI success is not a substitute.
