# IMIA CNF Rust companion

This crate is an executable companion to the Lean CNF model in
`formal/lean/IMIA/Complexity`.

## Scope

- Unary natural prefix encoding and total prefix decoding.
- Literal, clause, and formula serialization matching the Lean definitions.
- Prefix decoders that preserve unconsumed suffixes.
- Exact syntax-only formula decoding that rejects trailing bits.
- A non-breaking validated decoder that additionally rejects out-of-range literal indices.
- CNF evaluation, structural well-formedness, and assignment-certificate checking.
- Unit tests for round trips, truncation, malformed inputs, empty clauses/formulas,
  and assignment correctness.

## Decoder contracts

- `decode_formula` is the syntax-only API. It parses one complete formula and
  rejects trailing bits, but it does not impose the semantic variable-range
  invariant.
- `decode_formula_well_formed` is the validated API. It first applies the
  exact syntax decoder, then rejects any literal whose zero-based variable
  index is greater than or equal to the declared variable count. This matches
  the acceptance condition enforced by Lean's `decodeCNFFormula`.
- `decode_formula_prefix` remains a syntax-only prefix parser and preserves
  unconsumed suffix data. No existing decoder behavior has been changed.

## Run

```sh
cargo fmt --check
cargo test --manifest-path rust/imia-cnf/Cargo.toml
cargo clippy --manifest-path rust/imia-cnf/Cargo.toml --all-targets -- -D warnings
```

The Rust implementation is not a substitute for Lean proofs. A passing Rust test
suite is executable evidence, not a proof of universal correctness or a polynomial
runtime theorem. The current unary encoding is intentionally simple and is not
claimed to be size-optimal.

## CNF structural graph baselines

The `structural` module constructs deterministic simple graphs from a
well-formed `Formula`:

- **Primal:** one vertex per variable; an edge joins variables co-occurring
  in a clause.
- **Dual:** one vertex per clause; an edge joins clauses sharing a variable.
- **Incidence:** variable vertices first, then clause vertices; an edge joins
  each variable to every clause in which it occurs.

Repeated occurrences within one clause are deduplicated, and polarity is
ignored for graph structure. Adjacency lists are sorted. The module reports
vertex/edge counts, degrees, and connected-component counts.

This is a graph-construction baseline only. It does not implement treewidth,
h-modularity, consensus/conflict width, OBDD width, or a SAT solver. Those
measures must be added only with verified definitions and explicit algorithmic
and certificate boundaries.


## Tree-decomposition certificate verification

The `tree_decomposition` module accepts a proposed bag family and an
undirected tree over bag indices. It checks graph validity, vertex coverage,
edge coverage, the tree condition, and the running-intersection property.
On success it returns the decomposition width (maximum bag size minus one).

This result is a **certified upper bound** on treewidth. It is not an exact
treewidth computation and does not prove that a smaller decomposition is
impossible. The cost of finding the decomposition is not included in the
verification result. For the empty graph, this crate adopts width 0 by
convention and accepts any nonempty bag-index tree whose bags are all empty.

The verifier is deliberately independent of a decomposition generator: callers
can supply certificates from external tools, and malformed certificates are
rejected. Rust tests provide executable validation of the implementation; a
formal Lean correspondence/proof remains a separate obligation.


## Solver-output witness verification

The `verify-sat-output` CLI command parses conventional SAT solver status and
assignment records, rejects status-only UNSAT output, and verifies a complete
assignment against the exact DIMACS formula. The parser rejects duplicate,
missing, out-of-range, and unterminated assignments. It is exercised alongside
the independent C++17 checker on shared adversarial fixtures by
`cpp/imia-cnf/tests/test_cross_language_sat.sh`.



## DRAT UNSAT certificate verification

The `verify-drat` command checks RUP and RAT additions, deletion steps, and requires a final derived empty clause. Verification binds to exact DIMACS bytes using SHA-256; callers may pin the expected digest with `--source-sha256`. This is finite certificate checking, not a solver-correctness theorem or P-vs-NP result. Lean formalization and independent reproduction remain separate obligations.


## E25 deterministic benchmark inputs (implementation pending hosted verification)

The `e25` module provides bounded deterministic random k-CNF, planted-satisfiable k-CNF, and graph-coloring-derived CNF generators. It records generator version, parameters, seed, SHA-256, and byte count; generated DIMACS is parsed back before returning, and structural metrics include variable/clause/literal counts and a clause-width histogram. The generator is an input/evidence foundation only: it does not execute a solver or establish a complexity-theoretic result.


## E25-04/E25-05 controlled solver process execution

The `e25_runner` module provides two APIs:

- `run_solver_process` preserves the E25-04 direct-child invocation behavior for compatibility. It has no wall-clock deadline or output bound.
- `run_solver_process_bounded` adds a nonzero wall-clock timeout and an independent retained-byte limit for stdout and stderr. Each stream continues to be drained after its retention limit is reached, and the result reports `timed_out`, `stdout_truncated`, and `stderr_truncated` separately from the child exit status. A timeout kills and reaps the direct child; it is not reported as successful completion.

The bounded API limits retained output memory per stream, but it does not impose CPU or memory limits on the child and does not terminate descendant processes. If descendants inherit output pipes, pipe-drain completion is also bounded by the same overall deadline; workers are detached rather than joined indefinitely and can remain alive until inherited descriptors close. This is **not an OS sandbox** and must not be treated as sufficient isolation for hostile solver binaries. Platform-specific process-tree containment and resource controls remain separate obligations.

## E25-06 Linux isolated solver execution

The `e25_isolated` module adds a Linux-only resource-enforced runner while
preserving the E25-04 and E25-05 APIs unchanged. It creates a dedicated process
group and applies inherited `RLIMIT_CPU`, `RLIMIT_AS`, `RLIMIT_FSIZE`, and
`RLIMIT_NOFILE` limits in the child pre-exec hook, before the solver image is
executed. Stdout/stderr retention remains independently bounded. On wall-clock
timeout, pipe-drain deadline, or direct-child completion, the runner sends
SIGKILL to the complete process group and reaps the direct child.

Resource values are hard and soft per-process rlimits; descendants inherit
these limits unless they have permission to alter them. CPU is cumulative CPU
time in seconds, not a scheduler quota. Address-space limits are virtual-memory
limits, not a precise resident-set cap. File-size and open-file limits apply
per process. This process-group/rlimit boundary is not a complete hostile-code
sandbox: a process able to create a new session or otherwise escape its process
group may require stronger containment such as cgroups, namespaces, seccomp,
and an external supervisor. Non-Linux targets return an explicit unsupported
error from the new API. The older runner APIs remain available unchanged.

## E25-06 Linux process-tree isolation and resource limits

On Linux, the optional `e25_isolation` module adds
`run_solver_process_isolated`. It starts the solver in a dedicated process
group, applies inherited per-process `RLIMIT_CPU`, `RLIMIT_AS`,
`RLIMIT_FSIZE`, and `RLIMIT_NOFILE` limits before exec, bounds stdout/stderr
retention, and kills the process group when the wall-clock or pipe-drain
deadline expires. The direct child is reaped on the normal timeout path.

These limits are per process, not aggregate process-tree quotas. A descendant
that deliberately creates a new session/process group may escape group
termination. This is not a complete sandbox: it does not configure namespaces,
seccomp, cgroups, filesystem or network policy, credentials, or a disposable
container/VM. Use a separately managed container or VM for hostile binaries.
The legacy E25-04/E25-05 APIs remain unchanged for compatibility. This module
is Linux-only; other operating systems require their own containment backend.
The E25-06 regression suite checks inherited CPU, address-space, open-file,
and file-size limits separately. CPU exhaustion is exercised with a busy
child; address-space and descriptor limits are observed through the child's
shell limits; file-size enforcement is exercised by a descendant attempting
to write beyond its inherited limit. These are Linux-hosted tests and do not
establish aggregate process-tree quotas or complete hostile-code containment.
