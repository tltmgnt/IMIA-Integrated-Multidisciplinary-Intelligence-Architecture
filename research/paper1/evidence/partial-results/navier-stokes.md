# Navier–Stokes partial theorem: the unforced energy identity

**Classification:** established a priori identity for smooth decaying solutions; not global regularity or breakdown.

Let \(u:\mathbb R^3\times[0,T]\to\mathbb R^3\) and \(p\) be a sufficiently smooth solution of
\[
\partial_tu+(u\cdot\nabla)u=\nu\Delta u-\nabla p,\qquad \nabla\cdot u=0,
\]
with \(\nu>0\). Assume sufficient spatial decay (or periodic boundary conditions) to justify integration by parts and eliminate boundary fluxes.

**Theorem.**
\[
\frac12\frac{d}{dt}\|u(t)\|_{L^2}^2+\nu\|\nabla u(t)\|_{L^2}^2=0.
\]

**Proof.** Take the Euclidean inner product of the equation with \(u\), integrate over space, and treat the terms separately. The time term is
\(\int u\cdot\partial_tu=\frac12\frac d{dt}\|u\|_2^2\).
For convection,
\[
\int u\cdot (u\cdot\nabla)u
=\int u\cdot\nabla(|u|^2/2)
=-\int (\nabla\cdot u)|u|^2/2=0.
\]
For pressure,
\(\int u\cdot\nabla p=-\int p\,\nabla\cdot u=0\).
For viscosity,
\(\nu\int u\cdot\Delta u=-\nu\int|\nabla u|^2\).
Combining the identities yields the result. \(\square\)

Integrating in time gives
\[
\|u(t)\|_2^2+2\nu\int_0^t\|\nabla u(s)\|_2^2\,ds=\|u(0)\|_2^2.
\]

**What this establishes.** Kinetic energy is nonincreasing and enstrophy is integrable in time for solutions in the stated smooth class.

**What it does not establish.** The estimate does not provide a uniform-in-time bound for a scale-critical norm sufficient to continue a 3D solution smoothly, nor does it construct data/forcing proving Fefferman alternative (C) or (D). In particular, the time integral of \(\|\nabla u\|_2^2\) does not bound \(\|\nabla u(t)\|_\infty\). NS-03 and NS-04 remain OPEN.

**Dependencies.** Smoothness, divergence-free condition, decay/periodicity, and justified integrations by parts. No weak-to-strong uniqueness or continuation criterion is assumed.
