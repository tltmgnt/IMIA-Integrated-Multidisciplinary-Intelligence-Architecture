# Milestone 141 — Controlled proof-search execution interface

## Purpose

Connect IMIA's candidate planning layer to a bounded, candidate-specific prover
execution boundary. This milestone defines the request and evidence contract; it
does not itself launch Lean, execute arbitrary commands, or accept proofs.

## Request contract

`ProofSearchRequest` binds:
- candidate and problem identifiers;
- exact candidate statement (hashed as UTF-8 SHA-256);
- registered source digest;
- named runner profile and argument tuple;
- declared Lean version;
- timeout and maximum combined output size.

A production runner must independently enforce its profile allowlist, working
directory, filesystem/network policy, resource limits, Lean toolchain pin, and
timeout. The request's argument tuple is data, not a shell command.

## Execution contract

`execute_proof_search(request, runner=None)` returns:
- `NOT_RUN`: no runner was supplied;
- `EXECUTED`: injected runner returned exit code zero;
- `TIMED_OUT`: injected runner reported timeout;
- `FAILED`: nonzero/absent exit code, invalid runner response, exception, or
  output-limit violation.

The runner is injected as a callable and must return `RunnerResult`. The module
never invokes a shell, subprocess, network, or filesystem operation. Runner
exceptions are recorded by exception type only to avoid persisting secret-bearing
exception messages.

## Evidence and acceptance boundary

Every record binds the candidate ID, problem ID, statement digest, source digest,
runner profile/identity, declared toolchain, arguments, exit status, captured
output, and deterministic result digest.

**EXECUTED is not PROVED.** A zero exit code reports only that the configured
runner reported successful execution. It does not establish that the file
contains the intended theorem, that the theorem matches the source problem, that
the imports/axioms are acceptable, or that the result has been independently
reproduced. Every record therefore retains `proof_validity=NOT_VERIFIED`.

This milestone does not mutate proof obligations, semantic reviews, proof
registry state, or acceptance status. Independent verification, axiom auditing,
statement fidelity, provenance validation, and acceptance remain separate gates.

## Test

```bash
python -m unittest discover -s tests -p test_proof_search_execution.py -v
```

Tests use injected fake runners only; they do not require or execute Lean.
