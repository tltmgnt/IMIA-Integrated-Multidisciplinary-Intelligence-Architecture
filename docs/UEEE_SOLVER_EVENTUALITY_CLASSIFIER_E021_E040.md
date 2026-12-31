# UEEE solver-execution eventuality classifier E021-E040

## Scope

This increment adds a typed Rust candidate classifier for the canonical solver-execution event family E021-E040. It consumes a caller-captured `SolverExecutionObservation` and emits zero or more event candidates using the existing canonical IDs.

The classifier does not launch a solver, collect operating-system evidence, persist event occurrences, execute recovery, update the universal registry, or authorize a TECT-X transition. Those remain separate integration and assurance obligations.

## Event mapping

| ID | Trigger | Observation required |
|---|---|---|
| E021 | Solver starts normally | `spawned=true` |
| E022 | Solver unavailable | `spawned=false` |
| E023 | Solver crashes | Explicit supervisor-provided `process_crashed=true`; a nonzero exit alone is not called a crash |
| E024 | Solver exits successfully with SAT | Strict status parser reports SAT after normal successful termination |
| E025 | Solver exits successfully with UNSAT | Strict status parser reports UNSAT; certificate verification remains separate |
| E026 | Solver reports UNKNOWN | Strict status parser reports UNKNOWN |
| E027 | Solver exceeds time limit | Explicit `timed_out=true` |
| E028 | Solver exceeds memory limit | Explicit `memory_limit_exceeded=true` |
| E029 | Unexpected exit code | Explicit solver-adapter policy finding |
| E030 | Exit code contradicts reported outcome | Explicit consistency-check finding |
| E031 | Timeout flag contradicts process record | Explicit timing/process consistency finding |
| E032 | Solver returns no output | Both retained stdout and stderr are empty |
| E033 | Solver output is malformed | Strict status parser rejects nonempty output |
| E034 | Solver produces conflicting outputs | Explicit comparison finding |
| E035 | Solver finishes after declared timeout | Explicit deadline observation |
| E036 | Solver is interrupted by user | Explicit user-interruption observation |
| E037 | Solver is externally terminated | Explicit supervisor/actor observation |
| E038 | Solver runs with different configuration | Explicit configuration comparison finding |
| E039 | Solver binary differs from declared revision | Explicit binary provenance comparison finding |
| E040 | Nondeterministic solver behavior | Explicit repeated-run comparison finding |

## Evidence contract

The classifier rejects observations without:
- unique caller-assigned occurrence identity;
- full 40-character source commit;
- solver identity;
- lowercase SHA-256 input digest;
- one or more unique content-addressed artifact references.

Each candidate is bound to the observation occurrence and exact source commit. Multiple candidates may be emitted from one observation when distinct conditions coexist. Candidate verification remains `UNVERIFIED` and governance remains `PENDING`.

## Important interpretation boundaries

- A nonzero exit code is not automatically classified as a crash. E023 requires explicit supervisor evidence; E029 is an adapter-policy finding.
- SAT and UNSAT are reported statuses only. E024 does not validate a SAT assignment; E025 does not validate an UNSAT certificate.
- Timeout, resource exhaustion, process interruption, and external termination remain distinct conditions.
- A classifier candidate is not a durable ResearchEventStore occurrence. Persistence and event lifecycle integration are not implemented here.
- This slice does not change the canonical catalog or claim six-dimensional coverage.

## Validation

Run:

```sh
cargo fmt --check
cargo test --manifest-path rust/imia-cnf/Cargo.toml
cargo clippy --manifest-path rust/imia-cnf/Cargo.toml --all-targets -- -D warnings
```

The module includes tests for all twenty event IDs, malformed provenance, multiple simultaneous conditions, non-promotion, and the separation between reported solver status and proof verification.

## Remaining work

1. Bind runner and supervisor observations to this classifier without synthesizing facts.
2. Persist each candidate through the authoritative ResearchEventStore using the established UEEE receipt contract.
3. Implement event-specific recovery and lifecycle guards.
4. Map only demonstrated component relationships in the canonical universal registry.
5. Add fault-injection, replay, concurrency, and independent reproduction evidence.
6. Update coverage fields only after exact-commit tests and governance review.
