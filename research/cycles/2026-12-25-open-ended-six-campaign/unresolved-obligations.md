# Unresolved Obligations — Initial Cycle Audit

Cycle status: INITIAL_CLAIM_AUDIT_IN_PROGRESS

| Campaign | Highest-value unresolved obligation | Current assurance boundary |
|---|---|---|
| Riemann | Reconstruct the decisive analytic inequality and independently audit the Lean proof, statement, axioms, and published objections. | External formal verification is reported; IMIA reproduction and complete human reconstruction are open. |
| Navier–Stokes | Verify every analytic estimate in the singular construction and its equivalence to Fefferman alternatives C/D. | Published theorem and Lean formalization exist; independent PDE review is open. |
| Yang–Mills | Prove a positive spectral threshold for all physical non-vacuum states on the constructed continuum theory. | Scoped existence assessment does not establish a mass gap. |
| Hodge | Construct algebraic cycles for arbitrary rational Hodge classes beyond known special cases. | General rational conjecture remains open. |
| BSD | Independently prove the rank-equality claim and separately address the full leading-coefficient formula. | Rank equality is a public claim under review; refined formula is not implied. |
| P versus NP | Establish an unrestricted Boolean complexity separation with a valid proof overcoming known barriers. | VP/VNP algebraic results do not establish P/NP separation. |

## Cycle-wide blockers

1. Full source pinning and exact statement equivalence for all external proof claims.
2. Independent clean-room replay of external Lean artifacts in their own toolchains.
3. Independent mathematical derivations, not just repeated compilation.
4. Qualified external reviewers and documented review scope.
5. Campaign-specific adversarial review and counterexample searches.
6. Cross-problem mappings with proved directions of implication.
7. Consolidated machine-readable results, hashes, and a final PDF after execution evidence is complete.

No target is marked solved or accepted.


## Executed bounded-model evidence

The ResearchOS integration artifact confirms six populated, domain-specific bounded models passed their in-scope checks. It also confirms zero formal verifications, zero independent reproductions, zero expert reviews, and zero accepted dossiers. The exact run, artifact ID, SHA-256, model scopes, and limitations are recorded in results.json and evidence-manifest.json.

The next cycle stage is not to multiply smoke tests. It is to independently replay external proof artifacts, reconstruct the relevant mathematical arguments, and create general proof obligations beyond the bounded models.
