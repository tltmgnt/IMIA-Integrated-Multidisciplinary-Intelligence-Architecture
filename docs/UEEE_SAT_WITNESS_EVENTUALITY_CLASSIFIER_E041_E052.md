# UEEE SAT witness eventuality classifier E041-E052

## Scope

This increment adds a typed Rust classifier for the SAT witness event family E041-E052. It consumes a caller-captured solver output, explicit CNF formula, source identity, formula digests, and content-addressed evidence references.

The implementation uses the existing strict SAT output parser and checks a complete parsed assignment against the supplied CNF clauses. It does not launch a solver, independently reproduce a result, or prove solver correctness.

## Event mapping

| ID | Trigger | Evidence source |
|---|---|---|
| E041 | Complete assignment satisfies supplied formula | Local parser and clause evaluator |
| E042 | Complete assignment violates a clause | Local parser and clause evaluator |
| E043 | Assignment omits a declared variable | Strict parser error |
| E044 | Variable assigned more than once | Strict parser error |
| E045 | Assignment references out-of-range variable | Strict parser error |
| E046 | Contradictory values for one variable | Explicit caller-captured observation |
| E047 | Assignment/formula digest mismatch | Captured and expected formula digests |
| E048 | Assignment valid only for a different formula | Explicit comparison observation |
| E049 | Multiple distinct satisfying assignments | Explicit repeated-witness observation |
| E050 | Witness parser crashes | Supervisor-captured crash observation |
| E051 | Rust and C++ witness checks disagree | Actual cross-language comparison observation |
| E052 | Independent checker unavailable | Checker availability observation |

## Assurance boundaries

- E041 is a local implementation check only. Candidate records remain `UNVERIFIED` and governance remains `PENDING`.
- Parser errors are not automatically called parser crashes; E050 requires explicit supervisor evidence.
- E046, E048, E049, E051, and E052 require caller-captured observations. The classifier does not fabricate these facts.
- Formula identity is bound by the supplied digest fields and exact source commit, but the caller remains responsible for proving that the digest was computed from the exact supplied formula bytes.
- The local clause evaluator is not an independent implementation and does not establish solver soundness.
- The classifier does not persist events in ResearchEventStore or update canonical registry coverage.

## Validation commands

```sh
cargo fmt --check
cargo test --manifest-path rust/imia-cnf/Cargo.toml
cargo clippy --manifest-path rust/imia-cnf/Cargo.toml --all-targets -- -D warnings
```

Tests cover valid and clause-violating assignments, missing/duplicate/out-of-range variables, explicit cross-system observations, provenance rejection, and non-promotion.

## Remaining integration

1. Bind exact runner-produced formula bytes and output bytes to the typed observation.
2. Independently recompute and verify formula digests at the trusted intake boundary.
3. Connect a genuinely independent witness checker and record its implementation identity.
4. Persist event candidates through the authoritative ResearchEventStore.
5. Add fault-injection, replay, and concurrency tests.
6. Update canonical registry mappings only after exact-head evidence and governance review.
