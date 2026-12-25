# RH partial theorem: symmetry of completed zeta zeros

**Classification:** established auxiliary theorem; not a proof of RH.

Let
\[
\xi(s)=\tfrac12 s(s-1)\pi^{-s/2}\Gamma(s/2)\zeta(s),
\]
the completed Riemann xi-function, with its entire continuation. The functional equation and reality of the coefficients imply
\[
\xi(s)=\xi(1-s),\qquad \xi(\overline{s})=\overline{\xi(s)}.
\]

**Theorem.** If \(\rho\) is a zero of \(\xi\), then \(1-\rho\), \(\overline{\rho}\), and \(1-\overline{\rho}\) are also zeros, with multiplicity preserved.

**Proof.** From \(\xi(\rho)=0\) and the functional equation, \(\xi(1-\rho)=0\). Complex conjugation gives \(\xi(\overline{\rho})=\overline{\xi(\rho)}=0\). Applying the functional equation to \(\overline{\rho}\) gives \(\xi(1-\overline{\rho})=0\). The functional equation and conjugation are identities of entire functions with nonvanishing change of variable, so they preserve zero multiplicity. \(\square\)

**What this establishes.** Nontrivial zeros occur in the standard symmetric configurations about the real axis and the critical line.

**What it does not establish.** Symmetry does not force a zero to lie on the critical line: an off-line zero can occur together with its reflected partners. The missing global assertion is that no such off-line orbit exists. Thus RH-03 remains OPEN; RH-01, RH-02, and RH-04 also remain OPEN pending exact source review and complete analytic bookkeeping.

**Dependencies.** Meromorphic continuation of \(\zeta\), the completed-\(\xi\) definition, the functional equation, and the conjugation identity. These are standard established facts; this note does not reprove their analytic construction.
