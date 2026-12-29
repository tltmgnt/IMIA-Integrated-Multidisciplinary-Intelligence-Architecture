import IMIA.Complexity.DRATWireRecordBridge

/-!
# R25-16 wire-record bridge fixtures

These kernel-checked examples pin the bounded representation behavior of the
Lean wire-field adapter against the versioned Rust typed-record contract:
operation identity, literal order, record order, and source-line provenance.

They are finite representation fixtures only. They do not parse JSON bytes,
prove Rust serde/tokenizer refinement, or establish that an executable checker
acceptance is represented by these records.
-/

namespace IMIA.Complexity.DRAT

/-- The shared Rust wire shape maps Add/Delete records in order, preserving
literal order and physical source-line provenance. -/
example :
    decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [1, -2], line := 2 }
      , { kind := .Delete, clause := [2], line := 3 }
      ] =
    some
      [ { kind := .add
          clause := [ { varId := 0, positive := true }
                    , { varId := 1, positive := false } ]
          sourceLine := 2 }
      , { kind := .removeActive
          clause := [ { varId := 1, positive := true } ]
          sourceLine := 3 }
      ] := by
  rfl

/-- Successful typed decoding has exactly one output per input record. -/
example :
    (decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [1], line := 1 }
      , { kind := .Delete, clause := [1], line := 2 }
      ]).map List.length = some 2 := by
  simp [decodeWireRecordsWithin, decodeWireRecordWithin, decodeWireClauseWithin, decodeWireLiteralWithin,
    minWireLiteral, maxWireLiteral]

/-- Mixed positive and negative literals retain their exact order in the
decoded Add/Delete record clauses. -/
example :
    (decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [3, -1, 2], line := 4 }
      , { kind := .Delete, clause := [-2, 1], line := 9 }
      ]).map (fun rs => rs.map ConcreteDRATRecord.clause) =
        some
          [ [ { varId := 2, positive := true }
            , { varId := 0, positive := false }
            , { varId := 1, positive := true } ]
          , [ { varId := 1, positive := false }
            , { varId := 0, positive := true } ] ] := by
  rfl

/-- The general collection clause theorem returns the same ordered
per-record literal decoding as the concrete fixture. -/
example :
    (([ { kind := .Add, clause := [3, -1, 2], line := 4 }
      , { kind := .Delete, clause := [-2, 1], line := 9 }
      ] : List WireDRATRecord).mapM
        (fun record => decodeWireClause record.clause)) =
      some
        [ [ { varId := 2, positive := true }
          , { varId := 0, positive := false }
          , { varId := 1, positive := true } ]
        , [ { varId := 1, positive := false }
          , { varId := 0, positive := true } ] ] := by
  rfl

/-- The general source-line projection theorem applies to a successful
mixed Add/Delete collection and preserves the physical line sequence. -/
example :
    (decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [1], line := 7 }
      , { kind := .Delete, clause := [1], line := 11 }
      ]).map (fun rs => rs.map ConcreteDRATRecord.sourceLine) =
        some [7, 11] := by
  rfl

/-- The general operation projection theorem retains Add/Delete identity. -/
example :
    (decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [1], line := 7 }
      , { kind := .Delete, clause := [1], line := 11 }
      ]).map (fun rs => rs.map ConcreteDRATRecord.kind) =
        some [ConcreteRecordKind.add, ConcreteRecordKind.removeActive] := by
  rfl

/-- Empty record sequences remain empty; they are not confused with a
single empty-clause record. -/
example : decodeWireRecordsWithin 3 [] = some [] := by
  rfl

/-- Empty clauses retain their operation tags; an empty deletion is not
silently rewritten as an addition or omitted. -/
example :
    decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [], line := 1 }
      , { kind := .Delete, clause := [], line := 2 }
      ] =
    some
      [ { kind := .add, clause := [], sourceLine := 1 }
      , { kind := .removeActive, clause := [], sourceLine := 2 }
      ] := by
  rfl

/-- A malformed zero literal rejects the complete wire-record collection. -/
example :
    decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [1, 0, -2], line := 1 } ] = none := by
  rfl

/-- A zero source line is rejected at the typed-record boundary. -/
example :
    decodeWireRecordsWithin 3
      [ { kind := .Delete, clause := [1], line := 0 } ] = none := by
  rfl

/-- The Rust i64 minimum is rejected rather than overflowing during absolute
value conversion to the zero-based Lean variable identifier. -/
example :
    decodeWireRecordsWithin 3
      [ { kind := .Add, clause := [-9223372036854775808], line := 1 } ] = none := by
  rfl


/-- The variable-index projection theorem covers positive and negative
wire literals without changing the one-based-to-zero-based convention. -/
example :
    decodeWireLiteral (-3) = some { varId := 2, positive := false } := by
  decide

/-- The polarity projection theorem agrees with the decoded sign bit for a
negative wire literal. -/
example :
    ∀ decoded, decodeWireLiteral (-7) = some decoded →
      decoded.positive = false := by
  intro decoded hdecode
  have hpositive := decodeWireLiteral_positive hdecode
  exact hpositive

/-- The variable-index projection theorem agrees with absolute-value
conversion for a nontrivial negative wire literal. -/
example :
    ∀ decoded, decodeWireLiteral (-7) = some decoded →
      decoded.varId = 6 := by
  intro decoded hdecode
  have hvar := decodeWireLiteral_varId hdecode
  exact hvar


/-- Every successfully decoded positive wire literal is nonzero. -/
example :
    ∀ decoded, decodeWireLiteral (1 : Int) = some decoded → (1 : Int) ≠ 0 := by
  intro decoded hdecode
  exact decodeWireLiteral_success_nonzero hdecode

/-- Every successfully decoded negative wire literal is nonzero. -/
example :
    ∀ decoded, decodeWireLiteral (-1 : Int) = some decoded → (-1 : Int) ≠ 0 := by
  intro decoded hdecode
  exact decodeWireLiteral_success_nonzero hdecode

/-- The general successful-decode contract excludes the terminator for
arbitrary signed wire inputs, not only the two concrete fixtures above. -/
example :
    ∀ (wireLiteral : Int) (decoded : Literal),
      decodeWireLiteral wireLiteral = some decoded → wireLiteral ≠ 0 := by
  intro wireLiteral decoded hdecode
  exact decodeWireLiteral_success_nonzero hdecode


/-- Positive boundary: the largest declared variable is accepted. -/
example :
    decodeWireLiteralWithin 2 2 =
      some { varId := 1, positive := true } := by
  decide

/-- Negative boundary: the largest declared variable is accepted with
negative polarity and the same zero-based variable identifier. -/
example :
    decodeWireLiteralWithin 2 (-2) =
      some { varId := 1, positive := false } := by
  decide

/-- The first positive identifier above the DIMACS header bound is rejected. -/
example : decodeWireLiteralWithin 2 3 = none := by
  decide

/-- The first negative identifier above the DIMACS header bound is rejected. -/
example : decodeWireLiteralWithin 2 (-3) = none := by
  decide

/-- No nonzero literal can be accepted when the DIMACS variable count is zero. -/
example : decodeWireLiteralWithin 0 1 = none := by
  decide

/-- Successful bounded decoding exposes the in-range variable obligation. -/
example :
    ∀ (variableCount : Nat) (wireLiteral : Int) (decoded : Literal),
      decodeWireLiteralWithin variableCount wireLiteral = some decoded →
      decoded.varId < variableCount := by
  intro variableCount wireLiteral decoded hdecode
  exact decodeWireLiteralWithin_success_in_range hdecode

/-- A clause containing an out-of-range literal fails as a whole; no prefix
or partial clause is returned. -/
example : decodeWireClauseWithin 2 [1, 3, -2] = none := by
  decide

/-- The empty clause remains valid at variable bound zero. -/
example : decodeWireClauseWithin 0 [] = some [] := by
  rfl


/-- Record-level bounded decoding accepts the inclusive positive and
negative DIMACS upper boundary while preserving operation and line. -/
example :
    decodeWireRecordWithin 2
      { kind := .Add, clause := [2, -1], line := 8 } =
    some
      { kind := .add
        clause := [ { varId := 1, positive := true }
                  , { varId := 0, positive := false } ]
        sourceLine := 8 } := by
  rfl

/-- A record with one literal above the header bound is rejected as a whole,
even when an earlier literal in that same record is valid. -/
example :
    decodeWireRecordWithin 2
      { kind := .Add, clause := [1, 3, -2], line := 8 } = none := by
  decide

/-- A later invalid record rejects the entire bounded record sequence; no
decoded prefix is returned. -/
example :
    decodeWireRecordsWithin 2
      [ { kind := .Add, clause := [1], line := 1 }
      , { kind := .Delete, clause := [-3], line := 4 }
      ] = none := by
  decide

/-- Zero-variable formulas admit empty clauses, but no nonzero literal. -/
example :
    decodeWireRecordsWithin 0
      [ { kind := .Add, clause := [], line := 1 } ] =
    some [ { kind := .add, clause := [], sourceLine := 1 } ] := by
  rfl

example :
    decodeWireRecordsWithin 0
      [ { kind := .Add, clause := [1], line := 1 } ] = none := by
  decide

/-- Every successful bounded record sequence has exactly the bounded
ordered clause projection specified by its input records. -/
example :
    ∀ (variableCount : Nat) (records : List WireDRATRecord)
      (decoded : List ConcreteDRATRecord),
      decodeWireRecordsWithin variableCount records = some decoded →
      records.mapM
        (fun record =>
          decodeWireClauseWithin variableCount record.clause) =
        some (decoded.map ConcreteDRATRecord.clause) := by
  intro variableCount records decoded hdecode
  exact decodeWireRecordsWithin_clauses hdecode

end IMIA.Complexity.DRAT
