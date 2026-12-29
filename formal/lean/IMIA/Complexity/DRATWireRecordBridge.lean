import IMIA.Complexity.DRATConcreteRecordBridge

/-!
# R25-16 typed wire-record representation bridge

This module converts the already-decoded JSON wire fields emitted by Rust
into the Lean semantic record type. It does not parse JSON bytes, prove that
the Rust tokenizer/JSON serializer is correct, or validate RUP/RAT steps.
Those remain separate refinement obligations.
-/

namespace IMIA.Complexity.DRAT

/-- Operation tag used by the versioned Rust JSON wire contract. -/
inductive WireRecordKind where
  | Add
  | Delete
  deriving DecidableEq, Repr

/-- The JSON-decoded field representation of one Rust DratRecord. -/
structure WireDRATRecord where
  kind : WireRecordKind
  clause : List Int
  line : Nat
  deriving Repr

/-- The bounded Rust decoder accepts signed i64 literals except zero and
i64::MIN. Keep the representation bridge's domain identical to that wire
contract rather than accepting arbitrary Lean integers. -/
def minWireLiteral : Int := -9223372036854775807

def maxWireLiteral : Int := 9223372036854775807

/-- Convert an accepted nonzero signed, one-based Rust literal into the
zero-based Lean variable representation. Zero is the record terminator;
i64::MIN and values outside the accepted signed-i64 interval are rejected. -/
def decodeWireLiteral (literal : Int) : Option Literal :=
  if literal = 0 ∨ literal < minWireLiteral ∨ maxWireLiteral < literal then
    none
  else
    some {
      varId := literal.natAbs - 1
      positive := decide (0 < literal)
    }

/-- Decode a clause only when every wire integer is a nonzero literal. -/
def decodeWireClause (clause : List Int) : Option (List Literal) :=
  clause.mapM decodeWireLiteral

/-- The operation-tag interpretation is explicit and independent of
clause decoding, so its preservation can be stated and audited separately. -/
def decodeWireKind : WireRecordKind → ConcreteRecordKind
  | .Add => ConcreteRecordKind.add
  | .Delete => ConcreteRecordKind.removeActive

/-- Convert a validated wire record into the semantic record shape used by
the R25-16 conditional transition theorem. -/
def decodeWireRecord (record : WireDRATRecord) :
    Option ConcreteDRATRecord :=
  if record.line = 0 then
    none
  else
    match decodeWireClause record.clause with
    | none => none
    | some clause =>
        some {
          kind := decodeWireKind record.kind
          clause := clause
          sourceLine := record.line
        }

/-- A successfully decoded individual record retains its source-line
provenance exactly. -/
theorem decodeWireRecord_sourceLine
    {record : WireDRATRecord}
    {decoded : ConcreteDRATRecord}
    (hdecode : decodeWireRecord record = some decoded) :
    decoded.sourceLine = record.line := by
  simp only [decodeWireRecord] at hdecode
  split at hdecode
  · contradiction
  · split at hdecode
    · contradiction
    · cases hdecode
      rfl

/-- A successfully decoded individual record retains its Add/Delete
operation identity exactly. -/
theorem decodeWireRecord_kind
    {record : WireDRATRecord}
    {decoded : ConcreteDRATRecord}
    (hdecode : decodeWireRecord record = some decoded) :
    decoded.kind = decodeWireKind record.kind := by
  simp only [decodeWireRecord] at hdecode
  split at hdecode
  · contradiction
  · split at hdecode
    · contradiction
    · cases hdecode
      rfl

/-- A successfully decoded record contains exactly the literal sequence
produced by decoding its wire clause. No literal is inserted, removed, or
reordered at the individual-record boundary. -/
theorem decodeWireRecord_clause
    {record : WireDRATRecord}
    {decoded : ConcreteDRATRecord}
    (hdecode : decodeWireRecord record = some decoded) :
    decodeWireClause record.clause = some decoded.clause := by
  simp only [decodeWireRecord] at hdecode
  split at hdecode
  · contradiction
  · split at hdecode
    · contradiction
    · cases hdecode
      assumption

/-- Decode an ordered collection of wire records without reordering records
or clauses. Failure of any record rejects the entire collection. The explicit
recursive definition exposes the one-record/one-output invariant to proofs. -/
def decodeWireRecords (records : List WireDRATRecord) :
    Option (List ConcreteDRATRecord) :=
  match records with
  | [] => some []
  | record :: rest => do
      let decodedRecord ← decodeWireRecord record
      let decodedRest ← decodeWireRecords rest
      pure (decodedRecord :: decodedRest)

/-- Successful collection decoding preserves cardinality exactly. In
particular, the decoder cannot silently drop, merge, or add records. -/
theorem decodeWireRecords_length
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode : decodeWireRecords records = some decoded) :
    decoded.length = records.length := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecords] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecords] at hdecode
      cases hrecord : decodeWireRecord record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest : decodeWireRecords rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [ih hrest]

/-- Successful collection decoding preserves the source-line sequence
position by position, not merely as an unordered set. -/
theorem decodeWireRecords_sourceLines
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode : decodeWireRecords records = some decoded) :
    decoded.map ConcreteDRATRecord.sourceLine =
      records.map WireDRATRecord.line := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecords] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecords] at hdecode
      cases hrecord : decodeWireRecord record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest : decodeWireRecords rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [decodeWireRecord_sourceLine hrecord, ih hrest]

/-- Successful collection decoding preserves the Add/Delete operation
sequence position by position. -/
theorem decodeWireRecords_kinds
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode : decodeWireRecords records = some decoded) :
    decoded.map ConcreteDRATRecord.kind =
      records.map (fun record => decodeWireKind record.kind) := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecords] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecords] at hdecode
      cases hrecord : decodeWireRecord record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest : decodeWireRecords rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [decodeWireRecord_kind hrecord, ih hrest]

/-- For every successfully decoded collection, the output clause list
is exactly the ordered mapM decoding of the input wire clauses. This lifts
literal sequence preservation from individual records to the complete proof
record sequence. -/
theorem decodeWireRecords_clauses
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode : decodeWireRecords records = some decoded) :
    records.mapM (fun record => decodeWireClause record.clause) =
      some (decoded.map ConcreteDRATRecord.clause) := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecords] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecords] at hdecode
      cases hrecord : decodeWireRecord record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest : decodeWireRecords rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [decodeWireRecord_clause hrecord, ih hrest]

/-- The wire terminator value is never accepted as a literal. -/
theorem decodeWireLiteral_rejects_zero :
    decodeWireLiteral 0 = none := by
  simp [decodeWireLiteral]

/-- The Rust i64 minimum is explicitly rejected by its bounded decoder. -/
theorem decodeWireLiteral_rejects_i64_min :
    decodeWireLiteral (-9223372036854775808) = none := by
  simp [decodeWireLiteral, minWireLiteral]

/-- Values above the accepted signed-i64 maximum are rejected. -/
theorem decodeWireLiteral_rejects_i64_overflow :
    decodeWireLiteral 9223372036854775808 = none := by
  simp [decodeWireLiteral, maxWireLiteral]

/-- Rust's positive one-based literal maps to Lean variable zero, positive. -/
example : decodeWireLiteral 1 = some { varId := 0, positive := true } := by
  decide

/-- Rust's negative two maps to Lean variable one, negative. -/
example : decodeWireLiteral (-2) =
    some { varId := 1, positive := false } := by
  decide

/-- The lowest accepted Rust literal remains in-domain. -/
example : decodeWireLiteral (-9223372036854775807) ≠ none := by
  simp [decodeWireLiteral, minWireLiteral, maxWireLiteral]

/-- The highest accepted Rust literal remains in-domain. -/
example : decodeWireLiteral 9223372036854775807 ≠ none := by
  simp [decodeWireLiteral, minWireLiteral, maxWireLiteral]

/-- A zero source line is rejected to match the wire schema's minimum of one. -/
theorem decodeWireRecord_rejects_zero_line (record : WireDRATRecord)
    (hline : record.line = 0) :
    decodeWireRecord record = none := by
  simp [decodeWireRecord, hline]



/-- A successful literal decode preserves the exact zero-based variable
index obtained from the absolute value of the signed one-based wire literal. -/
theorem decodeWireLiteral_varId
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode : decodeWireLiteral wireLiteral = some decoded) :
    decoded.varId = wireLiteral.natAbs - 1 := by
  simp only [decodeWireLiteral] at hdecode
  split at hdecode
  · contradiction
  · cases hdecode
    rfl

/-- A successful literal decode preserves the sign bit: positive wire
integers decode to positive literals, and negative wire integers decode to
negative literals. -/
theorem decodeWireLiteral_positive
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode : decodeWireLiteral wireLiteral = some decoded) :
    decoded.positive = decide (0 < wireLiteral) := by
  simp only [decodeWireLiteral] at hdecode
  split at hdecode
  · contradiction
  · cases hdecode
    rfl


/-- Successful literal decoding excludes the zero clause terminator. This
lifts the decoder's zero-rejection boundary into a reusable precondition for
any downstream theorem consuming a decoded literal. -/
theorem decodeWireLiteral_success_nonzero
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode : decodeWireLiteral wireLiteral = some decoded) :
    wireLiteral ≠ 0 := by
  intro hzero
  subst wireLiteral
  rw [decodeWireLiteral_rejects_zero] at hdecode
  contradiction


/-- Refine the signed-i64 wire decoder with the DIMACS header's variable
count. Rust's text parser rejects every nonzero literal whose absolute,
one-based variable identifier exceeds this bound. -/
def decodeWireLiteralWithin (variableCount : Nat) (literal : Int) :
    Option Literal :=
  match decodeWireLiteral literal with
  | none => none
  | some decoded =>
      if decoded.varId < variableCount then some decoded else none

/-- A successful variable-bounded decode proves that the zero-based variable
identifier lies inside the declared DIMACS variable domain. -/
theorem decodeWireLiteralWithin_success_in_range
    {variableCount : Nat}
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode :
      decodeWireLiteralWithin variableCount wireLiteral = some decoded) :
    decoded.varId < variableCount := by
  unfold decodeWireLiteralWithin at hdecode
  cases hraw : decodeWireLiteral wireLiteral with
  | none =>
      simp [hraw] at hdecode
  | some raw =>
      by_cases hbound : raw.varId < variableCount
      · simp [hraw, hbound] at hdecode
        cases hdecode
        exact hbound
      · simp [hraw, hbound] at hdecode

/-- Decode a clause under the same declared-variable bound used by the Rust
DRAT text parser. One out-of-range literal rejects the complete clause. -/
def decodeWireClauseWithin (variableCount : Nat) (clause : List Int) :
    Option (List Literal) :=
  clause.mapM (decodeWireLiteralWithin variableCount)


/-- Decode a complete typed record under the DIMACS variable bound. Unlike
the legacy unbounded adapter, this entry point makes the formula domain an
explicit input and rejects the record if any literal is outside it. -/
def decodeWireRecordWithin (variableCount : Nat) (record : WireDRATRecord) :
    Option ConcreteDRATRecord :=
  if record.line = 0 then
    none
  else
    match decodeWireClauseWithin variableCount record.clause with
    | none => none
    | some clause =>
        some {
          kind := decodeWireKind record.kind
          clause := clause
          sourceLine := record.line
        }

/-- Decode an ordered typed-record sequence under one shared DIMACS bound.
The Option traversal is all-or-nothing: one malformed or out-of-range record
rejects the complete sequence. -/
def decodeWireRecordsWithin (variableCount : Nat)
    (records : List WireDRATRecord) : Option (List ConcreteDRATRecord) :=
  match records with
  | [] => some []
  | record :: rest => do
      let decodedRecord ← decodeWireRecordWithin variableCount record
      let decodedRest ← decodeWireRecordsWithin variableCount rest
      pure (decodedRecord :: decodedRest)

/-- Successful bounded record decoding retains the exact bounded clause
projection, including literal order and cardinality. -/
theorem decodeWireRecordWithin_clause
    {variableCount : Nat}
    {record : WireDRATRecord}
    {decoded : ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordWithin variableCount record = some decoded) :
    decodeWireClauseWithin variableCount record.clause =
      some decoded.clause := by
  unfold decodeWireRecordWithin at hdecode
  split at hdecode
  · contradiction
  · split at hdecode
    · contradiction
    · cases hdecode
      assumption

/-- A successful bounded collection decode is exactly the ordered bounded
clause decoding of every input record. This is the record-level refinement
obligation; JSON byte parsing and Rust Serde refinement remain separate. -/
theorem decodeWireRecordsWithin_clauses
    {variableCount : Nat}
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordsWithin variableCount records = some decoded) :
    records.mapM
      (fun record => decodeWireClauseWithin variableCount record.clause) =
      some (decoded.map ConcreteDRATRecord.clause) := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecordsWithin] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecordsWithin] at hdecode
      cases hrecord : decodeWireRecordWithin variableCount record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest : decodeWireRecordsWithin variableCount rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [decodeWireRecordWithin_clause hrecord, ih hrest]

end IMIA.Complexity.DRAT
