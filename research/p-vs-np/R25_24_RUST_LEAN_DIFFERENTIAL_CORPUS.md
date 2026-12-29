# R25-24 — Rust/Lean differential JSON corpus

**Status:** implementation committed to a draft PR; exact-head checks and independent reproduction pending.  
**Dependency:** R25-23 merged on main.  
**Scope:** shared finite corpus for the Rust Serde typed-record contract and the Lean JSON-byte bounded decoder.

## Changes
- Adds a versioned JSON corpus of 20 named cases with explicit variable bounds and expected accept/reject outcomes.
- Adds a Rust integration test using a strict Serde record type with denied unknown fields, required fields, enum tags, signed-i64 literals, and u64 source lines.
- Adds a Lean executable that reads the same corpus file and evaluates every embedded JSON input with the existing bounded JSON-byte decoder.
- Extends the dedicated Rust-to-Lean bridge workflow to run both language checks against the same checked-in corpus.
- Covers valid empty and ordered Add/Delete records, inclusive literal/source-line boundaries, zero and out-of-range literals, signed-i64 and u64 overflow, malformed/non-array JSON, wrong types, missing/extra/duplicate fields, unknown tags, and fractional/exponent numeric syntax.

## Verification contract
The Rust test and Lean executable independently consume the same corpus and compare actual parser/decoder outcomes to the shared expected verdict. A mismatch fails the corresponding job. This is finite differential evidence for the enumerated cases only; it is not an all-input parser refinement theorem.

## Explicit non-claims
This increment does not establish full Rust tokenizer/Serde-to-Lean refinement, CNF-byte correspondence, DRAT database-state simulation, general DRAT soundness, or any P-vs-NP result. Keep the PR draft until exact-head Rust, Lean, and relevant assurance checks pass and a separate clean-checkout reproduction is recorded.
