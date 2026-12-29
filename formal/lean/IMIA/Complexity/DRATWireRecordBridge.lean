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

/-- Convert a nonzero signed, one-based Rust literal into the zero-based
Lean variable representation. Zero is the record terminator, never a literal. -/
def decodeWireLiteral (literal : Int) : Option Literal :=
  if literal = 0 then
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
theorem decodeWireLiteral_rejects_zero :
    decodeWireLiteral 0 = none := by
  simp [decodeWireLiteral]

/-- Rust's positive one-based literal maps to Lean variable zero, positive. -/
example : decodeWireLiteral 1 = some { varId := 0, positive := true } := by
  decide

/-- Rust's negative two maps to Lean variable one, negative. -/
example : decodeWireLiteral (-2) =
    some { varId := 1, positive := false } := by
  decide

end IMIA.Complexity.DRAT
