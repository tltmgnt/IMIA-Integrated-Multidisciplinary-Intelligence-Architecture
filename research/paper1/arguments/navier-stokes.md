# Navier–Stokes — unrestricted mathematical argument programme

Status: research analysis; no global regularity or blow-up theorem claimed. The proof must establish one exact Fefferman alternative (A)–(D).

For a smooth divergence-free unforced solution on R^3 with sufficient decay, multiplying by u and integrating gives
(1/2) d/dt ||u(t)||_2^2 + nu ||grad u(t)||_2^2 = 0.
This controls kinetic energy and time-integrated enstrophy, but alone does not bound all scale-critical quantities needed to preclude 3D singularities.

For vorticity omega=curl u:
partial_t omega + (u dot grad)omega = (omega dot grad)u + nu Delta omega.
The vortex-stretching term is the central 3D obstruction; it does not appear in the same form in 2D.

NS-01: choose and preserve one of (A)–(D).
NS-02: preserve exact smoothness, decay, forcing, periodicity and bounded-energy conditions.
NS-03: derive an estimate controlling the full continuum problem with explicit constants/dependencies.
NS-04: prove global continuation for (A/B), or construct admissible data/forcing and prove nonexistence in the required class for (C/D).

Unrestricted avenues:
A. Critical regularity: prove an unconditional global bound in a scale-invariant class for all allowed data.
B. Vorticity geometry: quantify depletion/alignment of vortex stretching strongly enough to close at critical scale.
C. Pressure/nonlocal analysis: exploit pressure Poisson and singular-integral cancellation with estimates valid on the full domain.
D. Breakdown: construct exact smooth admissible data and forcing and prove no global solution in the required class.

The energy identity is established partial progress, not a solution; it does not imply a uniform bound on grad u in L-infinity or critical norms. CMI's update reports settlement claims under scrutiny; obtain and review the actual proof and identify which exact alternative it purports to establish.
