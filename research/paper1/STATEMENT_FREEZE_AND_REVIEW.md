# Paper 1.0 — exact target statement freeze and independent review

Snapshot date: 2026-12-25. Authority: official Clay Mathematics Institute (CMI) problem descriptions. This is a provisional transcription freeze; byte-level PDF hashes and independent human countersignatures remain outstanding.

## Status caveat

CMI's 23 December 2026 update reports an announced RH proof, a proposed BSD solution with formal verification, and claims that Navier–Stokes has been settled. CMI says rigorous human understanding and scrutiny remain necessary. The individual pages still label RH, BSD and Navier–Stokes “Active”; Yang–Mills and Hodge are “Unsolved”. These claims are tracked separately and are not treated as accepted solutions. CMI prize rules require qualifying publication, two years, and general acceptance.

## P1-RH — Riemann Hypothesis

Official source: E. Bombieri, https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf, 11 pages, target on page 1.
Official source title: Problems of the Millennium: the Riemann Hypothesis.\n
Let zeta(s) be the meromorphic continuation of sum(n^-s), initially defined for Re(s)>1. Its trivial zeros are -2,-4,... . Target:
For every complex rho, if zeta(rho)=0 and rho is not a trivial zero, then Re(rho)=1/2.
Equivalent Bombieri formulation: all zeros of the completed entire xi(t), with s=1/2+it, are real. The universal quantifier includes every nontrivial zero, not a finite height interval.

## P1-PNP — P versus NP

Official source: Stephen Cook, https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf, 12 pages, §1.
Official source title: The P Versus NP Problem.\n
Fix a finite alphabet Sigma with at least two symbols and the standard deterministic/nondeterministic Turing-machine model. P consists of languages decided by deterministic machines in polynomial time. NP consists of languages L for which there exist a polynomial-time verifier R and constant k such that w is in L iff there exists y with |y| <= |w|^k and R(w,y). The target is P=NP or P!=NP. This is a uniform Turing-machine question; nonuniform circuit lower bounds are not substituted.

## P1-NS — Navier–Stokes existence and smoothness

Official source: Charles L. Fefferman, https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf, 6 pages, alternatives (A)–(D), pages 1–2.
Official source title: Existence and Smoothness of the Navier–Stokes Equation.\n
For incompressible u,p on R^3 x [0,infinity), viscosity nu>0:
partial_t u + (u dot grad)u = nu Delta u - grad p + f; div u=0; u(x,0)=u0(x).
CMI accepts a proof of any one of four alternatives: (A) global smooth finite-energy solution for every smooth divergence-free rapidly decaying initial datum on R^3 with f=0; (B) corresponding global smooth periodic solution on R^3/Z^3 with f=0; (C) smooth rapidly decaying data and forcing on R^3 for which no solution satisfying Fefferman's smoothness and bounded-energy conditions exists globally; or (D) the corresponding periodic breakdown alternative. The exact decay, periodicity, smoothness and energy requirements are Fefferman's numbered conditions (4)–(11). No domain, forcing, or solution class may be changed.

## P1-YM — Yang–Mills existence and mass gap

Official source: Arthur Jaffe and Edward Witten, https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf, 14 pages, §4.
Official source title: Quantum Yang–Mills Theory.\n
For every compact simple gauge group G, prove that a non-trivial quantum Yang–Mills theory exists on R^4 and has a mass gap Delta>0. Existence includes axiomatic properties at least as strong as those cited by Jaffe–Witten. The target includes local gauge-invariant quantum fields corresponding to curvature polynomials, prescribed short-distance behavior consistent with asymptotic freedom and perturbative renormalization, and the required quantum-field-theoretic axioms. A mass gap means the Hamiltonian spectrum has no spectrum in (0,Delta) above the vacuum energy, with the stated finite mass condition. A finite-volume or regulator-only gap is not the target.

## P1-BSD — Birch and Swinnerton-Dyer

Official source: Andrew Wiles, https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf, 5 pages, conjecture on page 2.
Official source title: The Birch and Swinnerton-Dyer Conjecture.\n
For an elliptic curve C/Q, Mordell–Weil rank r=rank C(Q), and Wiles's incomplete L-series L(C,s) (omitting Euler factors at primes dividing 2Delta), the target is:
L(C,s)=c(s-1)^r + higher order terms, with c nonzero.
Equivalently ord at s=1 of L(C,s) equals rank C(Q). Wiles separately describes a refined leading-coefficient formula for the completed L-series; it must not be conflated with the rank/order statement.

## P1-HODGE — Hodge Conjecture

Official source: Pierre Deligne, https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf, 5 pages, conjecture on page 2.
Official source title: The Hodge Conjecture.\n
For every smooth projective algebraic variety X over C and every codimension p, every rational Hodge class alpha in H^(2p)(X,Q) intersect H^(p,p)(X) is a rational linear combination of cohomology classes cl(Z) of algebraic cycles Z of codimension p. Rational coefficients are essential: the integral Hodge conjecture is a different statement and is false in general. The universal quantifier over all X,p,alpha is part of the target.

## Freeze protocol

Each record preserves the official CMI PDF URL, exact target transcription, stable local path, first-pass scope audit, and a separate named human reviewer with affiliation, expertise, conflict declaration, date, and signed decision. A source-byte SHA-256 is recorded only after the PDF bytes are ingested and hashed. A Git blob SHA or transcription digest must never be mislabeled as the PDF hash.

Until a human reviewer has compared the transcription line-by-line with the official PDF and countersigned it, status is FROZEN_PENDING_SECOND_REVIEW, not FROZEN_AND_REVIEWED. The assistant's first-pass audit is not independent human review.

## Independent statement reviewer checklist

1. Verify CMI source, title, author, page count.
2. Compare transcription line-by-line with the mathematical statement.
3. Confirm quantifiers, domains, hypotheses, exclusions, normalizations, alternatives, and solution concepts.
4. Identify any stronger/weaker formulation substituted.
5. Record corrections as a new version; never silently edit a frozen version.
6. Sign with name, institution, relevant expertise, conflict declaration, UTC date, and ACCEPT or REQUEST_CORRECTION.

## Independent reconstruction protocol

Only begin after a substantive argument artifact is submitted and hashed. A distinct researcher/team must declare conflicts; reconstruct from the frozen target and argument; use a distinct derivation or formalization environment; identify every imported theorem and verify its hypotheses; record all unreconstructed steps, counterexamples, hidden assumptions and missing cases; retain source, logs, environment/version data and independent digest; and obtain review by someone other than author or reproducer. A second run of original code, AI paraphrase, or finite diagnostic is not independent reconstruction. No reproduction receipts are prepopulated.

CMI rules: https://www.claymath.org/millennium-problems/rules/ .
