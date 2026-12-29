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

/-- Convert a validated wire record into the semantic record shape used by
the R25-16 conditional transition theorem. -/
def decodeWireRecord (record : WireDRATRecord) :
    Option ConcreteDRATRecord := do
  if record.line = 0 then
    failure
  let clause ← decodeWireClause record.clause
  let kind :=
    match record.kind with
    | .Add => ConcreteRecordKind.add
    | .Delete => ConcreteRecordKind.removeActive
  pure {
    kind := kind
    clause := clause
    sourceLine := record.line
  }

/-- Decode an ordered collection of wire records without reordering records
or clauses. Failure of any literal rejects the entire collection. -/
def decodeWireRecords (records : List WireDRATRecord) :
    Option (List ConcreteDRATRecord) :=
  records.mapM decodeWireRecord

/-- The wire terminator value is never accepted as a literal. -/
/-- Successful decoding is total over the supplied record list: no
record can be silently dropped, merged, or reordered. This cardinality
invariant is a first-order part of the typed representation contract. -/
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
      simp only [decodeWireRecords, List.mapM_cons] at hdecode
      cases hrecord : decodeWireRecord record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          simp only [hrecord] at hdecode
          cases hrest : decodeWireRecords rest with
          | none =>
              simp [hrest] at hdecode
          | some decodedRest =>
              simp only [hrest] at hdecode
              cases hdecode
              simp [ih hrest]

/-- If the complete collection decodes, every source record's physical line
is retained at the same list position. The theorem follows from the decoder's
record-local sourceLine assignment and the order-preserving mapM traversal. -/
theorem decodeWireRecords_source_lines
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
      simp only [decodeWireRecords, List.mapM_cons] at hdecode
      cases hrecord : decodeWireRecord record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          simp only [hrecord] at hdecode
          cases hrest : decodeWireRecords rest with
          | none =>
              simp [hrest] at hdecode
          | some decodedRest =>
              simp only [hrest] at hdecode
              cases hdecode
              simp [ih hrest, decodeWireRecord, record]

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


end IMIA.Complexity.DRAT
