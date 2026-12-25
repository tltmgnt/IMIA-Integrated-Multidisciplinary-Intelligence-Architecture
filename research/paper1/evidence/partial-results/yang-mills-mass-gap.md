# Yang–Mills partial theorem: finite-lattice partition function is finite and positive

**Classification:** elementary regulator-level fact; not continuum existence and not a mass-gap result.

Let \(\Lambda\) be a finite lattice with finite plaquette set \(P\), let \(G\) be a compact gauge group, and let \(U_e\in G\) be edge variables. In a fixed finite-dimensional unitary representation of dimension \(d\), define the Wilson action
\[
S_\Lambda(U)=\sum_{p\in P}\left(1-\frac1d\operatorname{Re}\operatorname{Tr}U_p\right),
\]
where \(U_p\) is the ordered plaquette holonomy. Since \(U_p\) is unitary, each eigenvalue has modulus one and \(\operatorname{Re}\operatorname{Tr}U_p\le d\); hence each summand is nonnegative. Also the summands are bounded above by \(2\).

With normalized Haar measure on the compact product space \(G^{E}\), define
\[
Z_\Lambda(\beta)=\int_{G^{E}}\exp(-\beta S_\Lambda(U))\,dU,\qquad \beta\ge0.
\]

**Theorem.** \(0<Z_\Lambda(\beta)\le1\).

**Proof.** The action is continuous and bounded on the compact configuration space, so the integrand is continuous and strictly positive. Since \(S_\Lambda\ge0\), the integrand is at most one. A strictly positive continuous function on a compact space has a strictly positive minimum, so its integral against normalized Haar measure is positive; the upper bound follows by integrating the pointwise bound \(e^{-\beta S_\Lambda}\le1\). \(\square\)

**What this establishes.** The finite-lattice, finite-volume partition integral is well-defined and positive for this standard compact-group regulator.

**What it does not establish.** No cutoff-uniform estimates, continuum limit, Osterwalder–Schrader reconstruction, local continuum fields, or positive lower spectral bound are obtained. In particular, finite-lattice positivity is not the required continuum mass gap. YM-02 through YM-04 remain OPEN.

**Dependencies.** Compactness of \(G\), normalized Haar measure, finite lattice, and a finite-dimensional unitary representation. This argument is deliberately confined to the regulator.
