# M69 — Six bounded reference formulations

## Scope

M69 introduces a second implementation path for the six finite campaign fixtures.
The reference module does not import `domain_campaign_models.py`. It uses
alternative computational formulations where feasible:

| Track | Reference formulation | Comparison scope |
|---|---|---|
| Riemann zeta | Trigonometric complex terms with compensated component sums | Two declared heights and N/2N truncations |
| Navier–Stokes | Separately organized Fourier-mode convolution and compensated energy sum | Same seeded 3D, finite-mode, one-step Galerkin case |
| Yang–Mills | SU(2) represented as 2×2 complex matrices | Same finite periodic 2^4 Wilson plaquette configuration |
| Hodge | Exact rational coordinate reconstruction in the divisor basis | P1×P1, codimension one, one rational class |
| BSD | Quadratic-residue multiplicity table | Local point counts at the seven declared good primes |
| P vs NP | Integer-bitmask enumeration and direct clause evaluation | The five finite cyclic 3-CNF instances |

The tests freeze each input envelope, hash the actual source files, execute both
paths on isolated copies, canonicalize outputs, and compare SHA-256 digests.

## Important independence qualification

These are separately structured reference formulations, but they were added
within the same implementation effort. The author identity fields in the
test receipts are explicitly marked unverified. Distinct source hashes and
different algorithms do not prove independent authorship, organizational
separation, or freedom from shared design assumptions.

Accordingly, M69 is **not counted as six externally independent reproductions**.
No independent reproduction count is increased. A qualified external author
must independently derive and implement the reference, disclose dependencies
and shared assumptions, and sign a receipt with an enrolled trusted key.
An external reviewer must then assess provenance and independence.

## Interpretation of MATCH

A MATCH establishes byte-equivalent normalized JSON outputs for the named
finite fixture and implementation versions. It does not establish:

- correctness of either model or fidelity to the universal target statement;
- a rigorous analytic truncation bound for the zeta computation;
- convergence of the Navier–Stokes discretization to a PDE solution;
- a continuum limit or mass gap for Yang–Mills theory;
- the Hodge conjecture beyond the selected surface and class;
- BSD rank or leading-term identities; or
- P versus NP.

The numerical normalizations used for floating-point tracks are explicit in
the test adapter. Their precision and error-control limitations remain part
of the campaign dossier. Formal proof, external review, and theorem acceptance
remain separate gates.

## Fail-closed policy

Any input digest mismatch, output mismatch, runner exception, invalid metadata,
or missing fixture is not a successful reproduction. M69 does not promote
claims. All six campaign-level theorem statuses remain unverified.
