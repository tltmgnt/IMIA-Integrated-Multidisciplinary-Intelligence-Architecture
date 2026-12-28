# Pinned DRAT-trim differential evidence

## Scope

This follow-up hardens the evidence produced by the E17 reference-comparison workflow already merged through PR #1004. It does not introduce another checker or duplicate the reference integration.

## Reference identity

- Repository: https://github.com/marijnheule/drat-trim
- Exact commit: `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`
- The workflow checks out this exact object ID and the harness independently checks `git rev-parse HEAD`.
- DRAT-trim is invoked in forward mode (`-f`) after its positional CNF and proof paths.

## Evidence artifact

The workflow emits `build/drat-reference-evidence.json` and uploads it as a GitHub Actions artifact. Schema version: `imia-drat-three-way-differential-v2`.

The manifest records the UTC creation time, repository identity, reference repository and exact commit, verified reference checkout HEAD and reference binary SHA-256, Rust and C++17 checker binary paths and SHA-256 digests, and for every case the origin, expected verdict, DIMACS SHA-256, proof SHA-256, exact argv, exit code, normalized verdict, duration, bounded stdout/stderr excerpts, three-way agreement, expected-verdict match, and a machine-readable failure list.

The harness writes the manifest even when one or more cases disagree, then exits nonzero. This preserves diagnostic evidence rather than losing the artifact at the first mismatch.

## Corpus and profile boundaries

The corpus contains the three upstream examples shipped with the pinned reference plus synthetic positive and negative fixtures. Synthetic negative cases use satisfiable source formulas when testing invalid or incomplete proofs. This avoids DRAT-trim's trivial-UNSAT shortcut, which can accept an already-unsatisfiable input without needing a proof trace.

Out-of-range proof-variable behavior is not compared as a shared-profile verdict: the bounded IMIA checkers enforce the DIMACS variable bound, while DRAT-trim can admit fresh proof variables. The Rust and C++ regression suites continue to test IMIA's stricter range policy independently.

## Reproduction

```sh
cargo build --release --manifest-path rust/imia-cnf/Cargo.toml --bin imia-cnf
c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror cpp/drat17_checker.cpp -o build/drat17-checker
git clone https://github.com/marijnheule/drat-trim.git /tmp/drat-trim
git -C /tmp/drat-trim checkout --detach 2e3b2dc0ecf938addbd779d42877b6ed69d9a985
gcc -D_GNU_SOURCE -std=c99 -O2 /tmp/drat-trim/drat-trim.c -o /tmp/drat-trim/drat-trim
python3 tests/drat17/reference_differential.py \
  --reference /tmp/drat-trim/drat-trim \
  --reference-repo /tmp/drat-trim \
  --reference-examples /tmp/drat-trim/examples
```

## Assurance boundary

A finite three-way differential corpus is empirical evidence, not a proof of checker equivalence or correctness. The reference implementation is not an infallible oracle. Binary DRAT, LRAT, solver-specific extensions, and parser-policy differences remain outside the bounded shared profile. Independent reproduction and adversarial review remain required. No P versus NP claim follows from this work.
