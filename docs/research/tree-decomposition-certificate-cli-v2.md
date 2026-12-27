# Tree-Decomposition Certificate CLI v2

Status: implemented and merged. The targeted PR #891 validation workflows passed on the final pull-request head.

## Invocation

From the repository root:

```sh
cargo run --manifest-path rust/imia-cnf/Cargo.toml -- \
  verify-tree-decomposition certificate.json --dimacs input.cnf
```

Write the JSON report to a file:

```sh
cargo run --manifest-path rust/imia-cnf/Cargo.toml -- \
  verify-tree-decomposition certificate.json --dimacs input.cnf \
  --report verification-report.json
```

The CLI reads the certificate and DIMACS as bytes. It hashes the exact byte
streams, parses the certificate as UTF-8 JSON, independently reconstructs the
selected CNF graph, and delegates decomposition validation to the existing
Rust checker.

## Exit status

- `0`: accepted certificate; the report status is `accepted_upper_bound`.
- `1`: rejected certificate; the report status is `rejected`.
- `2`: command-line, input/output, or report-serialization error.

A rejected certificate still produces a report when the report destination is
writable. The report records the source and certificate SHA-256 values and a
rejection reason. It does not invent graph metrics when verification fails.

## Report contract

The JSON report schema is
`imia-tree-decomposition-verification-report-v1`. It records status, claim,
checker package version, exact source and certificate hashes, graph kind and
hash, vertex and edge counts, computed width upper bound, elapsed checker
milliseconds, and rejection reason.

The accepted claim is deliberately restricted: the supplied decomposition is
valid and its computed width is an upper bound on treewidth. This is not an
optimality certificate, exact-treewidth result, SAT complexity result, or
P-vs-NP proof.

## Reproducibility limits

The report records the crate version, not a Git commit identifier; callers
should preserve the checker commit alongside the report in experiment
provenance. Verification time excludes file loading and JSON report writing.
The current CLI supports CNF-derived primal, dual, and incidence graphs.
Custom-graph certificates remain available through the library API and are
not accepted by this DIMACS CLI.

## Validation

PR #891 validation evidence (final PR head `cbbddc33f1253b6dd0c362bb4860e2f8988fd994`):

- Rust CNF formatting, tests, and Clippy: passed (workflow run `52032239833`).
- Lean-generated CNF fixtures checked by Rust: passed (workflow run `52032239830`).
- ResearchOS integration and six campaigns: passed (workflow run `52032239858`).

The PR was merged as `53898fb332381ab8d22417808ad372f821ab4fd0`. These checks validate the listed workflows; they do not establish exact treewidth, optimality, or a P-vs-NP result.
