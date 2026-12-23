# M50 — Counterfactual proof assurance

Classifies M47 experiment outcomes alongside M49 graph reconciliation, checking evidence digests and graph identity. This is a reporting layer, not a proof of causal or logical necessity.

A blocked variant can result from a timeout, missing axioms, compilation failure or other issues. A successful variant does not establish that the named lemma was actually removed. Review statement equivalence and isolation of the intervention independently. Digests are not authentication.

## Pending acceptance
- Execute Python tests and Lean fixtures on the exact commit.
- Verify baseline and variant theorem statement identity and actual isolated removal.
- Record environment and toolchain provenance and independently reproduce results.
- Review mismatched graph edges and experiment failure causes.
- Require human review; never promote a claim or infer logical necessity from a failed experiment.

The classifier consumes existing M47/M49 reports; it does not run Lean or experiments itself. M48 extraction remains unverified until a real fixture is run.
