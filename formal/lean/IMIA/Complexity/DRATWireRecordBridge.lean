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

/-- Successful decoding preserves the sign bit determined by the wire
literal's mathematical sign. -/
theorem decodeWireLiteral_positive
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode : decodeWireLiteral wireLiteral = some decoded) :
    decoded.positive = decide (0 < wireLiteral) := by
  unfold decodeWireLiteral at hdecode
  split at hdecode
  · contradiction
  · cases hdecode
    rfl

/-- Successful decoding preserves the zero-based variable identifier
obtained from the absolute one-based wire literal. -/
theorem decodeWireLiteral_varId
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode : decodeWireLiteral wireLiteral = some decoded) :
    decoded.varId = wireLiteral.natAbs - 1 := by
  unfold decodeWireLiteral at hdecode
  split at hdecode
  · contradiction
  · cases hdecode
    rfl

/-- The wire terminator zero is never accepted as a decoded literal. -/
theorem decodeWireLiteral_success_nonzero
    {wireLiteral : Int}
    {decoded : Literal}
    (hdecode : decodeWireLiteral wireLiteral = some decoded) :
    wireLiteral ≠ 0 := by
  by_contra hzero
  subst wireLiteral
  simp [decodeWireLiteral] at hdecode

/-- Decode a clause only when every wire integer is a nonzero literal. -/
def decodeWireClause (clause : List Int) : Option (List Literal) :=
  clause.mapM decodeWireLiteral

/-- The operation-tag interpretation is explicit and independent of
clause decoding, so its preservation can be stated and audited separately. -/
def decodeWireKind : WireRecordKind → ConcreteRecordKind
  | .Add => ConcreteRecordKind.add
  | .Delete => ConcreteRecordKind.removeActive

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


/-- A successful bounded record decode preserves the physical source line. -/
theorem decodeWireRecordWithin_sourceLine
    {variableCount : Nat}
    {record : WireDRATRecord}
    {decoded : ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordWithin variableCount record = some decoded) :
    decoded.sourceLine = record.line := by
  unfold decodeWireRecordWithin at hdecode
  split at hdecode
  · contradiction
  · split at hdecode
    · contradiction
    · cases hdecode
      rfl

/-- A successful bounded record decode preserves the Add/Delete tag. -/
theorem decodeWireRecordWithin_kind
    {variableCount : Nat}
    {record : WireDRATRecord}
    {decoded : ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordWithin variableCount record = some decoded) :
    decoded.kind = decodeWireKind record.kind := by
  unfold decodeWireRecordWithin at hdecode
  split at hdecode
  · contradiction
  · split at hdecode
    · contradiction
    · cases hdecode
      rfl

/-- A successful bounded record decode preserves its exact bounded clause. -/
theorem decodeWireRecordWithin_clause_exact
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

/-- Every successful bounded collection decode preserves record cardinality. -/
theorem decodeWireRecordsWithin_length
    {variableCount : Nat}
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordsWithin variableCount records = some decoded) :
    decoded.length = records.length := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecordsWithin] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecordsWithin] at hdecode
      cases hrecord :
          decodeWireRecordWithin variableCount record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest :
              decodeWireRecordsWithin variableCount rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [ih hrest]

/-- Bounded collection decoding preserves source-line provenance in order. -/
theorem decodeWireRecordsWithin_sourceLines
    {variableCount : Nat}
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordsWithin variableCount records = some decoded) :
    decoded.map ConcreteDRATRecord.sourceLine =
      records.map WireDRATRecord.line := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecordsWithin] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecordsWithin] at hdecode
      cases hrecord :
          decodeWireRecordWithin variableCount record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest :
              decodeWireRecordsWithin variableCount rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [decodeWireRecordWithin_sourceLine hrecord, ih hrest]

/-- Bounded collection decoding preserves Add/Delete identity in order. -/
theorem decodeWireRecordsWithin_kinds
    {variableCount : Nat}
    {records : List WireDRATRecord}
    {decoded : List ConcreteDRATRecord}
    (hdecode :
      decodeWireRecordsWithin variableCount records = some decoded) :
    decoded.map ConcreteDRATRecord.kind =
      records.map (fun record => decodeWireKind record.kind) := by
  induction records generalizing decoded with
  | nil =>
      simp [decodeWireRecordsWithin] at hdecode
      subst decoded
      rfl
  | cons record rest ih =>
      simp only [decodeWireRecordsWithin] at hdecode
      cases hrecord :
          decodeWireRecordWithin variableCount record with
      | none =>
          simp [hrecord] at hdecode
      | some decodedRecord =>
          cases hrest :
              decodeWireRecordsWithin variableCount rest with
          | none =>
              simp [hrecord, hrest] at hdecode
          | some decodedRest =>
              simp [hrecord, hrest] at hdecode
              cases hdecode
              simp [decodeWireRecordWithin_kind hrecord, ih hrest]

end IMIA.Complexity.DRAT
