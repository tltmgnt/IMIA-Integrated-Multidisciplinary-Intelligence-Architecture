# UEEE formal and cross-language integration classifier (E066–E080)

## Purpose

This increment adds a typed Rust adapter for recording observed outcomes across
Rust, C++, Lean, shared fixtures, dependency provenance, and independent
reproduction. It classifies only explicit observations. An absent field means
NOT_RUN / unknown and never becomes a failure event.

## Event mapping

| Event | Trigger |
|---|---|
| E066 | Explicit Rust build success |
| E067 | Explicit Rust formatting failure |
| E068 | Explicit Rust test failure |
| E069 | Explicit Clippy failure |
| E070 | Explicit C++ compilation failure |
| E071 | Explicit C++ witness-checker failure |
| E072 | Explicit disagreement between Rust and C++ results |
| E073 | Explicit Lean compilation failure |
| E074 | Explicitly incomplete Lean theorem |
| E075 | Explicitly missing proof-to-implementation correspondence |
| E076 | Explicit shared-fixture digest mismatch |
| E077 | Explicit dependency-version mismatch |
| E078 | Explicit cross-language bridge failure |
| E079 | Explicit disagreement between formal and executable semantics |
| E080 | A named independent implementation explicitly reproduces the result |

Positive E066/E080 events require positive observations. E080 additionally
requires a non-empty independent implementation identity. A successful local
build or independent reproduction is not a mathematical proof.

## Evidence and governance

Every observation requires a full source commit SHA and one or more
content-addressed SHA-256 evidence references. When supplied, exact fixture and
dependency-lock bytes are hashed and included in each candidate record.
Candidates are always emitted as `UNVERIFIED / PENDING`; this module does not
persist them, authorize execution, establish theorem truth, or accept evidence
through TECT-X.

The caller is responsible for supplying observations captured from actual
tool executions and independently checking whether two language results or
semantic interpretations agree. This adapter does not execute compilers,
checkers, Lean, or independent implementations, and does not infer missing
outcomes.

## Validation

Unit tests cover every event mapping, absence-versus-failure semantics,
positive-event requirements, candidate non-promotion, and evidence validation.
The repository CI results for the exact PR head remain the authoritative
software-test evidence; no test result is claimed by this document.
