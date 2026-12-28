# SAT Experiment Capture Contract

**Status:** Bounded computational evidence contract; not a P vs NP proof.

## Purpose

This contract adds a typed Rust capture manifest to the existing imia-cnf crate. It records what was run, on which finite CNF input, with which solver build and configuration, under which resource limits, and where raw artifacts are retained. It does not execute a solver or fetch artifacts.

The existing CampaignEvidenceRegistry remains authoritative for claim dependencies and independent reproduction. This manifest is a SAT-specific run receipt, not a parallel claim-state registry.

## Required capture

Each run records:

- stable experiment ID and an existing claim ID;
- dataset family, source, version, license, raw input URI and SHA-256;
- normalizer identity/version and CNF encoding;
- variable, clause and literal counts plus a clause-width histogram;
- solver name/version/source revision, exact argument vector and configuration;
- start/completion timestamps, measured duration, declared wall-time and optional memory budgets;
- seed, machine metadata, toolchain metadata and optional dependency-lock artifact;
- outcome (SAT, UNSAT, UNKNOWN, ERROR, TIMEOUT), exit code, timeout flag, and separate stdout/stderr/structured-result artifacts;
- explicit limitations.

All artifact digests are SHA-256 over exact retained bytes. The Rust API verifies only bytes supplied by the caller; it never downloads a URI. A digest establishes byte consistency, not origin authenticity or scientific validity.

## Validation boundaries

SatExperimentManifest.validate checks metadata, digest syntax, outcome/exit/timeout consistency, and histogram totals.

validate_against_formula additionally checks that the parsed CNF is well-formed and that manifest variable/clause/literal counts agree with the actual Formula.

verify_artifact_bytes recomputes every referenced artifact digest from caller-supplied bytes. Missing bytes and mismatches are errors, not warnings.

## Reproduction and claim governance

Independent reproduction is intentionally not a boolean field in this run receipt. Register the primary execution and independent replay through the existing CampaignEvidenceRegistry, which requires distinct implementation, operator and environment identifiers and compares retained outputs. Keep reproduction differences explicit.

The P vs NP evidence validator binds the evidence record to the canonical claim register. No capture, matching digest, SAT/UNSAT result on a finite benchmark, successful CI run, or independent replay promotes a claim automatically.

## Interpretation limits

- A SAT result is a satisfying assignment for the recorded instance only when solver output is independently checked against that exact formula.
- An UNSAT result requires a separately checkable proof certificate to carry proof-level weight; a solver status line alone is not a certificate.
- Finite benchmark outcomes do not establish an unrestricted algorithm, lower bound, or asymptotic runtime.
- Timeout, unknown, crash, malformed input, and failed runs must be retained rather than silently dropped.
- Benchmark strata and source-family boundaries must remain visible; do not pool incompatible encodings or leakage-prone splits.

Unit-test fixtures are synthetic software tests, not empirical SAT evidence.


## Independent C++ SAT witness verification

The `cpp/imia-cnf` component is an independent C++17 implementation. It parses
DIMACS CNF and verifies a complete satisfying assignment against the exact parsed
formula. It rejects malformed headers, clause-count mismatches, out-of-range
literals, incomplete/duplicate assignments, and non-satisfying witnesses.

The checker deliberately rejects an UNSAT status line. UNSAT evidence requires a
separately specified and independently checked proof-certificate format; a status
string is not sufficient. The C++ implementation does not invoke the Rust library,
so agreement on shared fixtures provides differential implementation evidence.
It is not a formal Rust/C++ refinement theorem and does not promote a research
claim.

CI compiles the checker under C++17 with strict warnings and runs positive and
adversarial fixtures. These fixtures are synthetic software tests, not empirical
SAT results.


## Outcome consistency matrix

The Rust validator and JSON Schema enforce the same process-level conventions:

| Outcome | Exit code | timed_out |
|---|---|---|
| SAT / UNSAT / UNKNOWN | exactly 0 | false |
| ERROR | nonzero or unavailable | false |
| TIMEOUT | nonzero or unavailable | true |

This is a capture-contract convention, not a claim that every solver uses identical native exit codes. Solver adapters must normalize native process results into this contract and retain the raw exit code and output artifacts. A timeout wrapper that returns zero must be normalized explicitly rather than silently recorded as TIMEOUT. The unit-test matrix exercises accepted and rejected combinations.

**Evidence boundary:** this matrix validates internal consistency of a run receipt. It does not independently validate a SAT witness, an UNSAT proof, solver correctness, or a mathematical claim. Solver-reported UNSAT remains unverified unless a separately identified checker validates a supported proof certificate against the exact CNF digest.


## Universal eventuality and state assurance

The companion [IMIA Ω∞ eventuality standard](eventuality/EVENTUALITY_MASTER_MATRIX.md) catalogs 160 identified event conditions and defines the required event record, state transitions, coverage dimensions, fault-injection plan, recovery/replay plan and acceptance gates. The machine-readable catalog is [EVENTUALITY_CATALOG.json](eventuality/EVENTUALITY_CATALOG.json); event records are specified by [EVENT_SCHEMA.json](eventuality/EVENT_SCHEMA.json).

Catalog presence is not implementation coverage. An event is covered only when its detection, classification, handling, evidence, recovery/terminal path and governance behavior are tested at the exact commit. The catalog is not claimed exhaustive. The existing CampaignEvidenceRegistry remains the authority for independent reproduction. No solver status, CI result or finite experiment promotes a P-vs-NP claim.
