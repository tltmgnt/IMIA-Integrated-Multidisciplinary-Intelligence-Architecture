# R25-23 — Rust Serde JSON bytes to bounded Lean decoder

**Status:** implementation committed; exact-head CI pending.  
**Scope:** executable JSON-byte parsing and typed-field conversion for the existing versioned DRAT record fixture.  
**Profile:** existing bounded typed-record wire shape: `kind`, `clause`, `line`; no parser-profile semantics changed.

## Implementation

- Added `DRATWireJsonDecoder.lean`, which reads JSON text from stdin using Lean's JSON parser.
- Requires a top-level array and record objects with exactly three fields: `kind`, `clause`, and `line`. Missing/extra keys, duplicate keys, unknown operation tags, wrong JSON types, decimal/exponent numeric tokens, zero source lines, and source lines outside the 64-bit Rust `usize` wire range fail closed. A lexical guard runs outside JSON strings before `Json.parse`, because Lean's `JsonNumber` normalizes some positive exponents into integral mantissas.
- Converts JSON integers into the existing signed-i64 wire representation, then invokes `decodeWireRecordsWithin` with an explicit DIMACS variable count. Zero literals, `i64::MIN`, values outside signed-i64, and literals outside the DIMACS variable domain are rejected by the existing bounded decoder.
- The positive test consumes the exact shared `rust/imia-cnf/tests/fixtures/drat_records.v1.json` bytes. It checks six ordered records, Add/Delete identity, exact ordered clauses, and physical source-line provenance.
- 23 runtime negative fixtures cover malformed JSON, object shape, unknown tags, wrong types, decimal and exponent numeric tokens (including exponent forms that are mathematically integral), zero/out-of-range literals, signed-i64 boundaries, zero/negative/non-integral/oversized lines, and duplicate object keys.
- Added a dedicated workflow that first runs the Rust Serde byte-for-byte shared-fixture test and then runs Lean against those same checked-in fixture bytes.

## Evidence boundary

The Rust integration test establishes that the bounded Rust parser serializes its records byte-for-byte to the shared fixture. The Lean executable parses those fixture bytes and applies the bounded typed-record conversion. Together these are an executable shared-fixture conformance check at this pinned positive corpus and negative Lean parser corpus.

This does **not** yet prove that every Rust-accepted byte string is accepted by Lean with identical semantics, nor that Rust's parser/tokenizer/Serde implementation refines the Lean parser for all inputs. It does not establish CNF-byte correspondence, database-state simulation, completion correspondence, general DRAT soundness, or P-vs-NP.

## Required verification

- Rust format and `drat_record_wire_contract` integration test.
- Pinned Lean 4.37.1 aggregate dependency build.
- Lean executable run over the exact shared fixture.
- Inspect the new workflow's exact-head job logs before promoting status.
- Independent clean-checkout reproduction of this R25-23 slice remains separate from the workflow pass.
