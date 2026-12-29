# R25-16 — byte-to-model bridge specification

**Status:** specification slice implemented; executable decoder and refinement proof NOT IMPLEMENTED.  
**Base:** `71fa1e3f9b2695868c480212cc1dc0bda230c09c`.  
**Scope:** define the exact obligations required before the abstract Lean DRAT sequence theorem may be used as evidence about the Rust/C++ byte checkers.

## 1. Current assurance boundary

The merged Lean development provides abstract transitions for RUP addition, RAT addition, and deletion of one active clause occurrence, and composes satisfiability preservation over finite sequences. The Rust checker consumes exact DIMACS and proof bytes, decodes text tokens, maintains a vector-backed clause database, evaluates RUP/RAT, and applies profile-specific deletion behavior.

There is currently no proved function connecting those byte-level parser operations to the Lean `DRATStep` relation. Therefore:

- The Lean theorem is a theorem about its abstract `List (List Literal)` transition model.
- Rust/C++ acceptance is executable evidence about their implemented parsers and checkers.
- Agreement between the two is not a refinement proof.
- No byte-level soundness, unrestricted DRAT compatibility, or P-vs-NP conclusion is claimed.

## 2. Immutable profile inputs

The bridge must be parameterized by an immutable profile identity, not by an implicit collection of parser defaults. The current Rust trace names:

- profile: `imia-text-drat-bounded-v1`
- grammar: `whitespace-token-records-v1`

Before a refinement theorem is attempted, the profile must freeze and version each of these decisions:

1. UTF-8 decoding and invalid-byte disposition.
2. Whole-line comment recognition and blank-line handling.
3. Whitespace tokenization across physical lines.
4. Deletion marker placement and record termination.
5. Signed integer syntax, integer bounds, and zero terminator meaning.
6. Clause duplicate-literal and tautology policy.
7. Variable-range validation against the parsed DIMACS header.
8. Clause ordering and duplicate-clause multiplicity.
9. Deletion of present non-unit, present unit, and absent clauses.
10. Terminal empty-clause and post-terminal suffix policy.

A profile revision changes the profile identity and requires new conformance evidence. It must not silently reinterpret existing evidence.

## 3. Concrete-to-abstract representation

The intended translation is:

- Exact CNF bytes `B_F` → UTF-8 text → DIMACS parser result → ordered abstract initial database `D₀`.
- Exact proof bytes `B_P` → UTF-8 text → token stream → ordered records.
- An addition record `Add(C)` → abstract clause `C`, preserving literal order and the declared duplicate/tautology policy.
- A deletion record `Delete(C)` → deletion of exactly one matching active occurrence, only when the profile says the record is an effective deletion.
- The record sequence → a sequence of `DRATStep` transitions whose endpoints are the concrete checker's abstract database snapshots.

This mapping must preserve clause occurrence multiplicity. It must not replace the list-backed database with a set unless a separate theorem proves that the chosen semantics are insensitive to multiplicity for every relevant operation.

## 4. Required proof obligations

| ID | Obligation | Minimum statement / evidence | Status |
|---|---|---|---|
| B16-01 | CNF decoder soundness | Every accepted DIMACS byte string decodes to the exact ordered initial clause database used by the executable checker. | NOT IMPLEMENTED |
| B16-02 | Proof tokenizer soundness | Every accepted proof byte string yields exactly the ordered token stream and line provenance used by the Rust parser. | EXECUTABLE TOKENIZER EXPOSED; FORMAL SOUNDNESS NOT PROVED |
| B16-03 | Record decoder soundness | Every accepted token prefix decodes to the same ordered add/delete records as the executable parser. | TYPED RUST DECODER IMPLEMENTED; LEAN CORRESPONDENCE NOT PROVED |
| B16-04 | Literal representation | Signed machine integers map to Lean literals without overflow, zero confusion, or variable-index drift. | NOT IMPLEMENTED |
| B16-05 | Clause representation | Literal order, duplicates, tautologies, and empty clauses obey one explicit cross-language policy. | NOT IMPLEMENTED |
| B16-06 | Database correspondence | Initial and post-step concrete databases correspond to Lean databases, including duplicate occurrences and order. | NOT IMPLEMENTED |
| B16-07 | Transition simulation | Every accepted concrete addition/deletion is simulated by the corresponding Lean `DRATStep`; no accepted operation is silently omitted. | NOT IMPLEMENTED |
| B16-08 | Completion correspondence | The concrete terminal-empty condition maps to the formal completion predicate; valid prefixes are not promoted to complete refutations. | NOT IMPLEMENTED |
| B16-09 | Failure separation | Syntax errors, unsupported profile features, invalid derivations, and operational failures remain distinct. | NOT IMPLEMENTED |
| B16-10 | Evidence binding | The theorem's concrete inputs are bound to the exact byte digests and profile identity in the retained evidence record. | NOT IMPLEMENTED |

## 5. Refinement theorem shape

The future Lean development should introduce an explicit decoder and relation rather than asserting correspondence informally. The target shape is:

```lean
def DecodesCNF (bytes : ByteArray) (database : Database) : Prop := ...
def DecodesProof (bytes : ByteArray) (records : List ProofRecord) : Prop := ...
def RefinesDatabase (concrete : ConcreteDatabase) (abstract : Database) : Prop := ...

theorem accepted_trace_refines_abstract_sequence
    (hcnf : DecodesCNF cnfBytes initial)
    (hproof : DecodesProof proofBytes records)
    (haccepted : ConcreteCheckerAccepts profile cnfBytes proofBytes)
    : ∃ final, DRATSequence initial final ∧
        ConcreteFinalDatabaseCorresponds profile cnfBytes proofBytes final := by
  ...
```

This is a specification sketch, not compilable Lean and not an existing theorem. The exact definitions must be derived from the pinned profile and executable parser, not copied from this sketch.

A separate completion theorem must establish that the profile's accepted terminal-empty derivation, together with the initial-database correspondence, entails unsatisfiability of the original CNF. The existing finite-sequence theorem only preserves satisfiability forward; it does not by itself establish this terminal-refutation theorem.

## 6. Adversarial bridge corpus

The proof and executable test suites must share immutable byte fixtures for at least:

- Empty proof; empty clause; empty source clause.
- Multiple clauses on one physical line and one clause split across lines.
- LF, CRLF, tabs, repeated whitespace, and blank/comment lines.
- Deletion marker at valid and invalid positions.
- Positive/negative literal extremes, zero, integer overflow, and out-of-range variables.
- Duplicate literals, complementary literals, and repeated source clauses.
- Delete one duplicate, delete all duplicates, then delete an absent occurrence.
- Present unit deletion versus absent unit deletion.
- Invalid addition after a valid prefix.
- Terminal empty clause followed by comments, valid records, malformed tokens, and invalid UTF-8.
- Truncation at every token/record boundary.

Each fixture must state the profile version, exact byte digest, expected syntax disposition, expected semantic disposition, and whether it reaches the formal model. Unsupported or unexamined suffix bytes must never be silently treated as checked operations.

## 7. Implementation sequence

1. Freeze the current bounded profile and its byte-level test vectors.
2. Extract or expose a typed record-decoding boundary in Rust without changing accepted/rejected behavior.
3. Add cross-language fixture serialization for the decoded initial database and proof records.
4. Define the Lean concrete record and database correspondence types.
5. Prove decoder soundness for the restricted grammar.
6. Prove each concrete transition simulates a Lean `DRATStep`.
7. Prove completion correspondence and the terminal-refutation theorem.
8. Run exact-head Rust/C++/Lean CI, inspect axiom output, and independently reproduce from a clean checkout.

Any change to parser semantics must be handled as a profile revision with new fixtures; do not combine a semantics change with the first bridge proof.

## 8. Acceptance and non-claims

R25-16 remains open until B16-01 through B16-10 are either proved or explicitly narrowed with a reviewed trust boundary. A passing Lean build of the existing abstract theorem does not satisfy these obligations. Rust/C++ differential agreement does not satisfy them either.

This increment does not implement a parser, prove refinement, establish full DRAT soundness, or prove P ≠ NP. Its deliverable is a traceable, falsifiable contract for the next executable/formal implementation slice.


## R25-16 typed decoder implementation

- Rust exposes `DratRecordKind::{Add, Delete}` and `DratRecord { kind, clause, line }`.
- `decode_drat_records(proof, vars)` decodes the complete byte stream under the existing bounded grammar. It is syntax-only and does not certify RUP/RAT or refutation completion.
- The checker uses the same `decode_next_record` incrementally, preserving its strict rejection of semantic records after a terminal empty clause and the adjudicated API's unexamined-suffix behavior.
- Regression coverage exercises record order, literal order, physical line provenance, multiple records per line, multiline records, invalid UTF-8, variable range, duplicate literals, tautologies, deletion marker truncation, and missing zero terminators.
- This is not a Lean parser-refinement proof. The concrete CNF decoder, cross-language fixture protocol, database correspondence, transition simulation, and completion theorem remain open.


## R25-16 typed-record semantic bridge increment

- Added `formal/lean/IMIA/Complexity/DRATConcreteRecordBridge.lean`.
- The Lean model now has a typed record shape (operation kind, ordered formal clause, source-line provenance) and an explicit transition relation requiring RUP, RAT, or active-clause deletion justification.
- Proved that every admitted typed-record transition maps to the existing abstract `DRATStep` relation, and inherited the abstract satisfiability-preservation theorem for those transitions.
- This proves a conditional semantic simulation for already-typed records. It does **not** prove that Rust bytes/tokenization/record decoding produce the Lean record, nor does it prove CNF byte decoding or terminal-refutation correspondence.
- Exact-head Lean compilation, aggregate axiom audit, and independent reproduction remain required. R25-16 remains IN PROGRESS.


## Shared Rust/Python wire fixture follow-up

- Added `rust/imia-cnf/tests/fixtures/drat_records.v1.json` as the shared positive fixture for the R25-16 typed-record wire boundary.
- The Rust integration test decodes actual mixed-CRLF proof bytes, serializes the resulting `DratRecord` values, and compares the exact pretty-serialized output byte-for-byte with the shared fixture.
- The Python JSON Schema validator reads and validates that same fixture instead of an independently hard-coded positive example. Six malformed negative schema instances and two signed-i64 boundary violations remain rejected.
- This establishes an executable Rust-serializer-to-shared-JSON-to-Python-schema contract after the typed Rust decoder. It does not establish Lean JSON decoding, CNF-byte correspondence, or a proof that Rust parser acceptance implies the Lean `ConcreteDRATRecord` model.
- Exact-head CI for PR #1086 is pending. The fixture increment remains IMPLEMENTED / NOT YET VERIFIED until its hosted checks complete.

## R25-16 typed wire representation increment

- Added `formal/lean/IMIA/Complexity/DRATWireRecordBridge.lean`, which maps the already-decoded Rust JSON wire fields (operation tag, signed literal list, and source line) into the existing Lean `ConcreteDRATRecord` representation.
- The conversion preserves record order and clause literal order through `List.mapM`; it rejects zero as a literal and maps signed one-based Rust variables to zero-based Lean variable identifiers.
- Added Lean examples for positive and negative literal conversion and rejection theorems for zero, `i64::MIN`, and values above the accepted signed-i64 maximum. The Lean record conversion also rejects source line zero, matching the schema's `minimum: 1` constraint.
- Tightened the typed-record JSON Schema to the nonzero signed-i64 range accepted by the Rust decoder. Added boundary-positive and out-of-range-negative schema fixtures.
- This increment begins B16-04/B16-05 at the decoded-field representation boundary only. It does not parse JSON bytes, prove Rust serde output correspondence, prove byte/tokenizer soundness, or establish database/transition/completion refinement.
- Exact-head Lean and schema-validator CI remain required. R25-16 remains IN PROGRESS.

## Lean wire-field fixture increment

The aggregate Lean target now imports `DRATWireRecordBridgeFixtures.lean`, which contains kernel-checked finite examples for:

- Add/Delete operation identity and record order.
- Literal order and one-based signed-literal to zero-based variable mapping.
- Source-line provenance.
- Empty additions and empty deletions.
- Rejection of zero literals, zero source lines, and the Rust `i64::MIN` boundary.

These fixtures verify selected computations of the Lean field-level adapter. They do not parse the shared JSON fixture, prove Rust serialization or tokenizer refinement, establish database-state correspondence, or close B16-01 through B16-10. Exact-head aggregate build, axiom inspection, and independent reproduction remain required.

## Record cardinality invariant increment

The typed decoder is now explicitly recursive, and Lean includes
`decodeWireRecords_length`: whenever the complete collection decodes
successfully, output cardinality equals input cardinality. This rules out
silent record omission, merging, or insertion at the Lean typed-field
boundary. A finite fixture exercises a two-record successful decode and
distinguishes an empty sequence from an empty-clause record.

This theorem does not yet establish a general source-line projection theorem,
operation-tag preservation theorem, or Rust byte/tokenizer-to-Lean refinement.
Those remain explicit open obligations. Exact-head aggregate build and
independent clean-checkout reproduction are still required.

## R25-17 — source-line and operation preservation

The wire-kind conversion is explicit in `decodeWireKind`. Lean now states
record-local theorems `decodeWireRecord_sourceLine` and
`decodeWireRecord_kind`, plus collection theorems
`decodeWireRecords_sourceLines` and `decodeWireRecords_kinds`.
For every successful full decode, these establish position-by-position
equality of source-line and Add/Delete operation projections. Finite examples
exercise a mixed Add/Delete collection with nonconsecutive source lines.

This remains a typed-field theorem. It does not prove that physical input
bytes, JSON tokens, Rust serde values, or runtime parser events correspond
to the Lean `WireDRATRecord` list. Byte-to-record refinement, literal
projection theorem, CNF database correspondence, and clean-checkout
reproduction remain open pending exact-head verification.

## R25-18 — ordered literal-sequence preservation

The Lean bridge now includes `decodeWireRecord_clause`, proving that a
successfully decoded record's clause is exactly the result of ordered
`decodeWireClause` conversion of its wire literal list. The collection
theorem `decodeWireRecords_clauses` lifts this result to every record in a
successfully decoded sequence: the ordered mapM of input wire clauses equals
the ordered output clause projection. Mixed-sign, nontrivial-order fixtures
exercise both Add and Delete records.

This establishes the typed-field literal sequence boundary in Lean, conditional
on successful typed-record decoding. It does not yet prove separate general
literal-sign or variable-index projection lemmas, nor that Rust bytes/JSON
parsing and serde values correspond to the Lean wire records. Exact-head
compilation, axiom audit, and independent reproduction remain required.
