# R25-24 — Rust/Lean differential JSON corpus

**Status:** repair commits pushed; exact-head checks running/pending and independent reproduction not yet performed.  
**Dependency:** R25-23 merged on main.  
**Scope:** shared finite corpus for the Rust Serde typed-record contract and the Lean JSON-byte bounded decoder.

## Changes
- Adds a versioned JSON corpus of 20 named cases with explicit variable bounds and expected accept/reject outcomes.
- Adds strict Serde deserialization to the production `DratRecord` / `DratRecordKind` types and tests those exact types (including unknown/duplicate-field rejection), rather than a parallel test-only record model. The production source-line field remains `usize`; the CI contract is explicitly 64-bit.
- Adds a Lean executable that reads the same corpus file and evaluates every embedded JSON input with the existing bounded JSON-byte decoder. A pre-parse guard rejects repeated known field-key spellings before Lean's JSON object normalization can erase duplicate-key evidence.
- Extends the dedicated Rust-to-Lean bridge workflow to run both language checks against the same checked-in corpus.
- Covers valid empty and ordered Add/Delete records, inclusive literal/source-line boundaries, zero and out-of-range literals, signed-i64 and u64 overflow, malformed/non-array JSON, wrong types, missing/extra/duplicate fields, unknown tags, and fractional/exponent numeric syntax.

## Verification contract
The Rust test and Lean executable independently consume the same corpus and compare actual parser/decoder outcomes to the shared expected verdict. A mismatch fails the corresponding job. This is finite differential evidence for the enumerated cases only; it is not an all-input parser refinement theorem.

## Explicit non-claims
This increment does not establish full Rust tokenizer/Serde-to-Lean refinement, CNF-byte correspondence, DRAT database-state simulation, general DRAT soundness, or any P-vs-NP result. Keep the PR draft until exact-head Rust, Lean, and relevant assurance checks pass and a separate clean-checkout reproduction is recorded.

## Repair diagnosis (PR #1122)

The first observed bridge run, `52641693999`, failed both jobs at the Rust formatting step and the Lean adversarial-corpus step. The available job-step summaries establish those failure points; full job logs were not retrievable through the connected GitHub interface, so no more specific original compiler diagnostic is asserted.

Code review identified two concrete assurance gaps and repaired them:
1. The Rust differential test used a parallel `WireRecord` / `WireKind` test-only model, so it did not exercise the production `DratRecord` representation. Production types now derive strict Serde deserialization, and the differential test deserializes those exact types.
2. Lean's JSON object representation normalizes duplicate keys. The shared corpus includes duplicate-key rejection, so the byte adapter now performs a conservative pre-parse duplicate-known-key guard before calling `Json.parse`.

The dedicated workflow now also triggers on pushes to this R25-24 branch. These changes are implementation-level repairs only; the exact-head run must confirm compilation, formatting, and Lean execution before the increment can be marked verified.
