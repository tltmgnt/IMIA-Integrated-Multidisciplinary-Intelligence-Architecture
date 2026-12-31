# UEEE UNSAT certificate eventuality classifier E053-E065

## Scope

This increment adds a typed Rust candidate classifier for canonical UNSAT-certificate events E053-E065. It uses the existing bounded text-DRAT checker and its conservative adjudicated API.

## Event mapping

| ID | Event | Detection basis |
|---|---|---|
| E053 | Valid supported UNSAT certificate | Existing checker returns ValidCompleteRefutation |
| E054 | Certificate missing | Missing or empty certificate bytes |
| E055 | Malformed certificate | Bounded text-DRAT syntax rejection |
| E056 | Invalid variable/clause reference | Out-of-range literal reference reported by checker |
| E057 | Invalid certificate inference | Derivation/source-bound checker rejection |
| E058 | Incomplete certificate | No complete adjudicated refutation |
| E059 | Certificate belongs to another formula | SHA-256 of exact DIMACS bytes differs from expected digest |
| E060 | Certificate checker crash | Explicit supervisor-captured crash observation |
| E061 | Checker-version disagreement | Explicit actual comparison result |
| E062 | Unsupported certificate format/profile | Explicit format observation or typed checker outcome |
| E063 | Only one checker available | No independent checker identity or unavailable observation |
| E064 | Missing provenance | Explicit upstream provenance-validation result |
| E065 | Independent reproduction failure | Explicit attempted-reproduction result |

## Assurance boundaries

- E053 is a successful result from the existing local bounded text-DRAT checker, not independent reproduction, solver soundness proof, or a general theorem.
- The checker profile is bounded text-DRAT. Other certificate formats are not silently treated as equivalent.
- Formula binding is computed over the exact supplied DIMACS bytes. The trusted intake layer must establish that these bytes are the intended experiment input.
- Events E060, E061, E063, E064 and E065 require actual supervisor or checker observations; the classifier does not invent them.
- Event candidates remain `UNVERIFIED` and `PENDING`.
- The classifier does not persist events to the authoritative registry or grant TECT-X acceptance.

## Validation

```sh
cargo fmt --check
cargo test --manifest-path rust/imia-cnf/Cargo.toml
cargo clippy --manifest-path rust/imia-cnf/Cargo.toml --all-targets -- -D warnings
```

Focused tests cover complete, missing, malformed, invalid, incomplete and wrong-formula certificates, out-of-range references, explicit checker/provenance observations, and provenance rejection.

## Remaining integration

1. Bind the formula and certificate byte streams to trusted intake receipts.
2. Run a genuinely independent checker with separately recorded implementation identity.
3. Establish independent clean-checkout reproduction.
4. Persist classified occurrences through ResearchEventStore.
5. Add fuzzing and differential tests for the E053-E065 boundary.
6. Update canonical registry coverage only after exact-head verification and governance review.
