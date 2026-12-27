# D11-R01 — Independent D10 registry reproduction

**Artifact:** IMIA-PVNP-D11-R01-001  
**Evidence class:** computational reproduction  
**Final reproduction state:** REPRODUCED_SAME_RESULT  
**Claim scope:** D10 registry structure and source-reference integrity only  
**Mathematical assessment:** NOT_ASSESSED

## Independent implementation

A standalone Rust executable, `verify-pvsnp-d10-registry`, independently parses the D10 synthesis JSON and the D7, D8, and D9 source registries. It does not import or call the Python D10 test implementation.

The checker verifies:

1. Exactly seven unique route identifiers (R1–R7), eight unique theorem identifiers (D8-T1–D8-T8), and sixteen unique attack identifiers (A1–A16).
2. No missing, duplicate, or dangling route-to-theorem and route-to-attack edges.
3. Reciprocal references in both directions for every route/theorem and route/attack edge.
4. D10 route identifiers resolve exactly to the D7 workstream identifiers; theorem and attack identifiers resolve exactly to D8 and D9.
5. R1 remains the P=NP branch and R2 remains the P≠NP branch.
6. Governance flags prohibit automatic claim promotion, treating route consensus as proof, or treating passing tests as theorem proof; the solution-claim flag remains false.

## Reproduction command

From the repository root:

```sh
cargo run --manifest-path rust/independent_review/Cargo.toml \
  --bin verify-pvsnp-d10-registry -- .
cargo test --manifest-path rust/independent_review/Cargo.toml \
  --bin verify-pvsnp-d10-registry
```

The repository Python test also invokes the Rust executable against the checked-out D7/D8/D9/D10 files and asserts the exact PASS marker, 7/8/16 registry counts, and MATHEMATICAL_VALIDITY: NOT_ASSESSED. On PR #908 exact head `2c4cd53359ac6ffc07a1834c77e8fb95d95652dc`, the Rust registry binary's adversarial unit tests passed 5/5, the D11 Python test module passed 12/12, and all 10 GitHub Actions workflows passed. Rust formatting, contract tests, and Clippy also passed.

## Acceptance and limitations

A successful run establishes that the audited JSON graph and source identifiers satisfy these mechanical integrity checks. It does not establish that any route is mathematically sound, that any theorem entry is true, or that P=NP or P≠NP.

This is a computational reproduction of registry structure, not independent mathematical reproduction. The checker is a separate Rust implementation; CI execution alone is not a second-person review. A reviewer receipt and statement-fidelity review remain separate governance steps.

**Review status:** computational reproduction is complete for the registry-structure scope. A second-person statement-fidelity review and reviewer receipt remain pending.

**Promotion rule:** no theorem or claim-state promotion is authorized by this artifact.
