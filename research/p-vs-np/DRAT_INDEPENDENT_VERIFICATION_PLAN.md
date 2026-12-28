# Independent DRAT Verification Plan

## Purpose

Reduce common-mode failure risk by comparing the IMIA Rust checker with independently developed implementations. A second executable is independent evidence only when codebase, version, build, and execution are recorded.

## Reference implementations

- drat-trim: https://github.com/marijnheule/drat-trim
- rate: https://github.com/krobelus/rate (independent codebase; same language does not itself establish independence)

Do not treat the repository's C++ SAT-witness checker as a DRAT verifier; its capability is different.

## Protocol

1. Freeze CNF and proof bytes; compute SHA-256 for each.
2. Pin reference source commit/release and binary digest.
3. Run each checker with documented options and resource limits.
4. Capture exact command, exit code, verdict, stdout/stderr, duration, and environment.
5. Compare verdicts; distinguish semantic disagreement from profile differences such as unit-clause deletion.
6. Minimize every disagreement and add it to the shared fixture corpus.
7. Do not accept an UNSAT result while an unexplained disagreement remains.
8. Preserve a machine-readable manifest linked to the exact IMIA commit.

## Manifest fields

source_sha256, proof_sha256, imia_commit, checker_name, checker_version, checker_source_commit, checker_binary_sha256, command, exit_code, verdict, duration_ms, stdout_sha256, stderr_sha256, environment, profile_notes.

## Acceptance

Agreement on a small fixture corpus is bounded evidence. Release acceptance additionally requires the target proof (if any), adversarial fixtures, and explanation of all profile differences. No external checker is assumed formally verified.
