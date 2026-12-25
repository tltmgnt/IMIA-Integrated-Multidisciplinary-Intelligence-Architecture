import IMIA.Complexity.CNFUnaryDecoder

/-!
# W27.59: Lean-generated fixtures for the Rust CNF companion

The output is a stable, line-oriented protocol consumed by the Rust verifier.
Each row contains a case name, serialized formula bits, assignment bits, and
the expected certificate-checker result. The expected result is computed by
Lean, not copied from a Rust implementation.
-/

namespace IMIA.Complexity

private def bitsToString (bits : List Bool) : String :=
  String.ofList (bits.map fun bit => if bit then '1' else '0')

private def fixtureRow (name : String) (formula : CNFFormula)
    (assignment : List Bool) : String :=
  String.intercalate "\t"
    [ name
    , bitsToString (encodeCNFFormula formula)
    , bitsToString assignment
    , if cnfAssignmentVerifier formula assignment then "1" else "0"
    ]

private def sampleFormula : CNFFormula :=
  { variableCount := 2
    clauses :=
      [ [ { variableIndex := 0, positive := true }
        , { variableIndex := 1, positive := false } ]
      , [ { variableIndex := 1, positive := true } ]
      ] }

private def fixtureRows : List String :=
  [ fixtureRow "satisfying_assignment" sampleFormula [true, true]
  , fixtureRow "rejecting_assignment" sampleFormula [false, false]
  , fixtureRow "empty_formula" { variableCount := 0, clauses := [] } []
  , fixtureRow "empty_clause" { variableCount := 0, clauses := [[]] } []
  , fixtureRow "zero_variable_unit" {
      variableCount := 1
      clauses := [[{ variableIndex := 0, positive := false}]]
    } [false]
  ]

def emitCNFFixtures : IO Unit := do
  IO.println "IMIA-CNF-FIXTURES-V1"
  for row in fixtureRows do
    IO.println row

end IMIA.Complexity

def main : IO Unit := IMIA.Complexity.emitCNFFixtures

#eval main
