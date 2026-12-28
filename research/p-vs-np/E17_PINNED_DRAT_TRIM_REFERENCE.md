# E17 — Pinned DRAT-trim reference differential verification

**Status:** merged via PR #1004 (`94e39e25ee8b15fc1e81743ee945ebec97625ed7`); all 12 reported PR check runs passed. Separate-environment reproduction and broader adversarial review remain outstanding.

## Objective

Add an external reference implementation to the existing Rust/C++17 DRAT differential path. The purpose is to expose common-mode defects and profile mismatches; three-way agreement is evidence, not a proof that any checker is correct.

## Pinned reference

- Project: [marijnheule/drat-trim](https://github.com/marijnheule/drat-trim)
- Pinned commit: `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`
- Build target: `make drat-trim`
- Invocation: `drat-trim -I -u -w FORMULA PROOF`
- License: upstream MIT; the workflow builds the upstream source at the pinned commit and does not copy its implementation into IMIA.

The commit is pinned by full object ID in both the workflow and test harness. The test harness records the compiled reference binary SHA-256, C++ checker SHA-256, and exact formula/proof byte digests for every case in `build/drat-reference-evidence.json`.

## Differential corpus

The workflow checks all three implementations against:
- Upstream `example-4-vars`, `example-Schur`, and `uuf-30-1` CNF/DRAT pairs from the pinned upstream tree.
- A small contradictory-unit RUP refutation.
- A proof with a syntactically valid record after the empty clause.
- A false empty-clause claim against a satisfiable formula.
- A nonredundant in-range clause addition.

Each case records expected acceptance, source/proof SHA-256, and each checker verdict. Any mismatch or unexpected result fails the job. The evidence JSON is uploaded as a workflow artifact.

## Reference-driven correction

The upstream DRAT-trim format documentation states that the proof is a sequence of clause additions/deletions, the empty clause establishes the refutation, and records after the empty clause are redundant and ignored. The C++ checker previously rejected trailing proof tokens while the Rust checker ignored them. E17 aligns the C++ terminal-empty handling with that documented behavior and adds a regression fixture. The three-way harness makes the behavior executable against the pinned implementation.

## Reproduction

The workflow:
1. Clones the upstream repository.
2. Checks out the exact pinned commit and verifies `git rev-parse HEAD`.
3. Builds the upstream reference.
4. Builds the Rust CNF CLI and strict-warning C++17 checker.
5. Runs the upstream examples and synthetic positive/negative cases against all three checkers.
6. Uploads the digest-bound verdict manifest.

Local reproduction after building the C++ checker and Rust crate:

```sh
git clone https://github.com/marijnheule/drat-trim.git /tmp/drat-trim
git -C /tmp/drat-trim checkout --detach 2e3b2dc0ecf938addbd779d42877b6ed69d9a985
gcc -D_GNU_SOURCE -std=c99 -O2 /tmp/drat-trim/drat-trim.c -o /tmp/drat-trim/drat-trim
mkdir -p build
c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror cpp/drat17_checker.cpp -o build/drat17-checker
cargo build --manifest-path rust/imia-cnf/Cargo.toml
python3 tests/drat17/reference_differential.py \
  --reference /tmp/drat-trim/drat-trim \
  --reference-examples /tmp/drat-trim/examples
```

## Assurance limits

- The pinned upstream implementation is a reference oracle, not a formal specification proof.
- A finite corpus cannot establish equivalence over all DRAT traces.
- DRAT-trim and IMIA may share conceptual or specification misunderstandings.
- The current test uses the upstream ASCII text parser; binary DRAT, LRAT, and solver-specific extensions remain out of scope for the IMIA bounded text profile. The bounded IMIA profile also rejects proof literals beyond the DIMACS header variable count; reference cases are deliberately restricted to that shared domain because DRAT-trim can admit fresh proof variables.
- The evidence manifest binds test inputs and checker binaries by SHA-256, but it does not prove the build toolchain or CI runner trustworthy.
- Independent reproduction on a separately administered environment and adversarial review remain outstanding.
- No P versus NP claim follows from this work.

## Acceptance criteria

- Full upstream reference commit is pinned and checked out in CI.
- Reference binary digest and per-case source/proof digests are retained in an artifact.
- Every corpus case has the same expected verdict from DRAT-trim, Rust, and C++.
- Existing Rust, C++ strict-warning, and sanitizer suites remain enabled.
- PR remains unmerged until exact-head checks and review evidence are complete.
