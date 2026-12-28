# E25 — scalable SAT benchmark engine

**Status:** architecture baseline plus deterministic Rust generator/metrics vertical slice. Solver execution and empirical evidence remain pending.

## Objective

Build a reproducible, bounded experimental harness for measuring SAT-solving behavior across declared instance families and controlled size parameters. E25 is an empirical measurement milestone, not a complexity-theory proof.

## Implemented vertical slice (pending hosted verification)\n\n`rust/imia-cnf/src/e25.rs` currently provides deterministic SplitMix64-based random k-CNF and planted-satisfiable k-CNF generators, a bounded graph-coloring-to-CNF generator, canonical DIMACS serialization, parser round-trip checks, formula metrics, and SHA-256/byte-count provenance. The generator algorithm/version and parameters are recorded. Unit tests cover deterministic replay, planted witness satisfaction, graph-family replay, metric recomputation, and malformed parameter rejection. This is not yet a complete benchmark runner: solver process supervision, time/resource limits, output validation orchestration, evidence manifest emission, and independent hosted reproduction remain pending.\n\n## Architecture

1. **Rust benchmark orchestrator** — primary executable; deterministic instance generation, process lifecycle, timeout handling, resource sampling, result normalization, and evidence serialization.
2. **Instance families** — versioned generators for at least: random k-CNF, planted-satisfiable k-CNF, and structured graph-derived CNF. Every generator records parameters and seed.
3. **Solver adapter** — invoke an explicitly configured external solver without shell interpolation; record executable identity, version, command arguments, configuration, and source revision. Solver output is untrusted and must be parsed and checked.
4. **Independent result validation** — SAT outcomes require an assignment checked against the exact input CNF. UNSAT outcomes require a supported proof artifact checked by the independent DRAT verifier; an UNSAT status string alone is not proof.
5. **Measurement layer** — wall time, peak resident memory where supported, exit code, timeout, proof bytes, assignment validation, and instance structural metrics. Unsupported measurements are null with a reason, never fabricated.
6. **Evidence layer** — canonical JSON manifest, exact input/output byte hashes, toolchain/environment identity, dataset/generator provenance, and an artifact integrity manifest.
7. **Analysis layer** — aggregate only compatible runs; report distributions and censored timeouts separately. Do not fit or claim asymptotic complexity from finite measurements.

## Initial bounded scope

- Rust-first executable implementation; Python limited to optional analysis adapters.
- Fixed-seed deterministic generation and replay.
- Configurable instance sizes and run limits.
- No network access during benchmark execution.
- Explicit resource caps and fail-closed process supervision.
- Preserve raw solver stdout/stderr and exact CNF bytes.
- No hidden solver substitution or unrecorded solver defaults.
- Benchmarks are opt-in and bounded; CI runs only a small smoke profile.

## Evidence schema proposal

`imia.p_vs_np.scalable_sat_benchmark.v1`

Required fields:
- benchmark and case identifiers;
- generator family, version, parameters, seed, and exact CNF SHA-256;
- formula counts and clause-width histogram;
- solver identity and exact argument vector;
- environment and toolchain identity;
- wall-time limit, observed duration, memory limit and measured peak if available;
- raw stdout/stderr references and hashes;
- normalized outcome: SAT, UNSAT, UNKNOWN, TIMEOUT, ERROR;
- SAT assignment or UNSAT proof artifact reference and independent verification result;
- limitations, unsupported metrics, and provenance.

## Acceptance criteria

- Replaying the same generator family, parameters, and seed yields byte-identical CNF.
- Every generated CNF parses and is well-formed; declared variable/clause/literal metrics match parsed bytes.
- Solver execution is bounded by explicit wall-time and memory limits where the platform supports them.
- No shell interpolation; arguments are passed as an argv vector.
- Timeout, signal termination, malformed output, missing artifacts, and resource measurement failures are represented distinctly.
- SAT assignments are checked against the exact CNF bytes.
- UNSAT is never promoted from status text alone; proof validation is required.
- Every retained artifact has a recomputable SHA-256 and byte count.
- Independent replay reproduces generated inputs and evidence validation.
- Reports distinguish raw observations, censored runs, and interpretation; no asymptotic claim is inferred from finite data.

## Non-goals

- Proving P ≠ NP or P = NP.
- Claiming a universal SAT solver performance bound.
- Treating timeouts as UNSAT or as exact runtime observations.
- Treating solver status output as proof evidence.
- Comparing runs across incompatible hardware/toolchains without explicit qualification.
- Treating peak memory as measured when the host lacks a reliable measurement facility.

## Dependencies and sequencing

- Reuse the existing Rust CNF parser, SAT assignment checker, DRAT verifier, and experiment-manifest structures where their contracts fit.
- Keep Lean as the formal verification environment; E25's benchmark results are empirical and do not become Lean theorems.
- Retain independent C++/DRAT validation as a separate checker boundary.
- Complete E25 unit and integration tests before any scale-up campaign.
