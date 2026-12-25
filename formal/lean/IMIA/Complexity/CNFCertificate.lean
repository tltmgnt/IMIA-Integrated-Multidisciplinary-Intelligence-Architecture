import Mathlib
import IMIA.Complexity.BinaryCertificate

/-!
# W27.54: concrete CNF assignment certificates

This module defines a finite CNF syntax, executable Boolean evaluation,
and the exact assignment-certificate correctness theorem. It does not
claim a bitstring parser or a polynomial-time Turing-machine witness.
-/

namespace IMIA.Complexity

/-- A literal is a variable index together with its polarity. -/
structure CNFLiteral where
  variableIndex : Nat
  positive : Bool
  deriving DecidableEq, Repr

/-- A clause is a finite disjunction of literals. -/
abbrev CNFClause := List CNFLiteral

/-- A CNF formula records its declared variable count and its clauses. -/
structure CNFFormula where
  variableCount : Nat
  clauses : List CNFClause
  deriving DecidableEq, Repr

/-- Evaluate a literal; an out-of-range variable defaults to false.
Accepted certificates below have exactly the declared variable count,
and the formula well-formedness predicate rules out out-of-range indices. -/
def evalCNFLiteral (assignment : List Bool) (literal : CNFLiteral) : Bool :=
  let value := assignment.getD literal.variableIndexIndex false
  if literal.positive then value else !value

/-- Evaluate a clause by disjunction. The empty clause is false. -/
def evalCNFClause (assignment : List Bool) (clause : CNFClause) : Bool :=
  clause.any (evalCNFLiteral assignment)

/-- Evaluate a CNF formula by conjunction. The empty formula is true. -/
def evalCNF (formula : CNFFormula) (assignment : List Bool) : Bool :=
  formula.clauses.all (evalCNFClause assignment)

/-- Every literal index is within the formula's declared variable range. -/
def CNFWellFormed (formula : CNFFormula) : Prop :=
  ∀ clause ∈ formula.clauses, ∀ literal ∈ clause,
    literal.variableIndexIndex < formula.variableCount

/-- Satisfiability with an explicit finite assignment of the declared size. -/
def CNFSatisfiable (formula : CNFFormula) : Prop :=
  ∃ assignment : List Bool,
    assignment.length = formula.variableCount ∧
      evalCNF formula assignment = true

/-- Concrete certificate checker: require the exact assignment length
and then evaluate every clause. -/
def cnfAssignmentVerifier (formula : CNFFormula)
    (assignment : List Bool) : Bool :=
  decide (assignment.length = formula.variableCount) &&
    evalCNF formula assignment

/-- The checker accepts exactly when the assignment has the declared
length and satisfies every clause. -/
theorem cnfAssignmentVerifier_correct (formula : CNFFormula)
    (assignment : List Bool) :
    cnfAssignmentVerifier formula assignment = true ↔
      assignment.length = formula.variableCount ∧
        evalCNF formula assignment = true := by
  simp [cnfAssignmentVerifier]

/-- CNF satisfiability is equivalent to the existence of an accepted
finite assignment certificate. -/
theorem cnfSatisfiable_iff_exists_verified_assignment
    (formula : CNFFormula) :
    CNFSatisfiable formula ↔
      ∃ assignment : List Bool,
        cnfAssignmentVerifier formula assignment = true := by
  constructor
  · rintro ⟨assignment, hlength, heval⟩
    exact ⟨assignment,
      (cnfAssignmentVerifier_correct formula assignment).2
        ⟨hlength, heval⟩⟩
  · rintro ⟨assignment, hverified⟩
    exact ⟨assignment,
      (cnfAssignmentVerifier_correct formula assignment).1 hverified⟩

/-- A simple structural size measure for the finite formula representation.
This is not yet a serialized bitstring length. -/
def cnfStructuralSize (formula : CNFFormula) : Nat :=
  formula.variableCount + formula.clauses.length +
    (formula.clauses.flatMap id).length

/-- Every accepted assignment has length bounded by the formula's
structural size, since its length is exactly the declared variable count. -/
theorem accepted_assignment_length_le_structural_size
    (formula : CNFFormula) (assignment : List Bool)
    (haccepted : cnfAssignmentVerifier formula assignment = true) :
    assignment.length ≤ cnfStructuralSize formula := by
  have hlength :=
    (cnfAssignmentVerifier_correct formula assignment).1 haccepted |>.1
  unfold cnfStructuralSize
  omega

/-- For well-formed formulas, every literal lookup in an accepted
assignment is in range. -/
theorem literal_index_lt_assignment_length
    (formula : CNFFormula) (assignment : List Bool)
    (haccepted : cnfAssignmentVerifier formula assignment = true)
    (hwell : CNFWellFormed formula)
    (clause : CNFClause) (hclause : clause ∈ formula.clauses)
    (literal : CNFLiteral) (hliteral : literal ∈ clause) :
    literal.variableIndexIndex < assignment.length := by
  have hlength :=
    (cnfAssignmentVerifier_correct formula assignment).1 haccepted |>.1
  exact lt_of_lt_of_eq (hwell clause hclause literal hliteral) hlength.symm

end IMIA.Complexity
