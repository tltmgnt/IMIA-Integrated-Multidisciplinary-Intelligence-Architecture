import Mathlib

/-!
# DRAT foundation: soundness of finite unit propagation

This module formalizes the semantic core needed by a RUP checker. It does
not yet formalize the Rust parser, RAT, proof-trace replay, or a complexity
bound. A propagation step is justified by a clause whose other literals are
already falsified by the current assumptions.
-/

namespace IMIA.Complexity.DRAT

/-- A propositional literal: a variable and its polarity. -/
structure Literal where
  variable : Nat
  positive : Bool
  deriving DecidableEq, Repr

/-- Complement a literal. -/
def Literal.negate (literal : Literal) : Literal :=
  { literal with positive := !literal.positive }

/-- Evaluate a literal in a Boolean assignment. -/
def evalLiteral (assignment : Nat → Bool) (literal : Literal) : Bool :=
  if literal.positive then assignment literal.variable
  else !(assignment literal.variable)

/-- Complementation reverses the Boolean value of a literal. -/
theorem eval_negate (assignment : Nat → Bool) (literal : Literal) :
    evalLiteral assignment literal.negate =
      !(evalLiteral assignment literal) := by
  cases h : literal.positive <;>
    simp [Literal.negate, evalLiteral, h]

/-- A clause is satisfied when at least one of its literals evaluates true. -/
def SatisfiesClause (assignment : Nat → Bool) (clause : List Literal) : Prop :=
  ∃ literal, literal ∈ clause ∧ evalLiteral assignment literal = true

/-- An assignment extends a set of assumptions when it makes every
assumed literal true. -/
def Extends (assignment : Nat → Bool) (assumptions : List Literal) : Prop :=
  ∀ literal, literal ∈ assumptions →
    evalLiteral assignment literal = true

/-- A clause is unit under the current assumptions when it contains the
candidate literal and every other literal is falsified by an assumption. -/
def UnitClause (assumptions : List Literal)
    (clause : List Literal) (unit : Literal) : Prop :=
  unit ∈ clause ∧
    ∀ literal, literal ∈ clause → literal ≠ unit →
      Literal.negate literal ∈ assumptions

/-- One sound unit-propagation step appends the forced literal. -/
def UnitStep (assumptions : List Literal)
    (clause : List Literal) (unit : Literal) : Prop :=
  UnitClause assumptions clause unit

/-- Every assignment extending the assumptions and satisfying a unit
clause must satisfy its remaining literal. -/
theorem unitClause_forces_literal
    (assignment : Nat → Bool)
    (assumptions clause : List Literal) (unit : Literal)
    (hext : Extends assignment assumptions)
    (hunit : UnitClause assumptions clause unit)
    (hsat : SatisfiesClause assignment clause) :
    evalLiteral assignment unit = true := by
  obtain ⟨witness, hwitness, hwitness_true⟩ := hsat
  by_cases hsame : witness = unit
  · simpa [hsame] using hwitness_true
  · have hneg_mem : Literal.negate witness ∈ assumptions :=
      hunit.2 witness hwitness hsame
    have hneg_true := hext (Literal.negate witness) hneg_mem
    rw [eval_negate] at hneg_true
    have hwitness_false : evalLiteral assignment witness = false := by
      simpa using hneg_true
    rw [hwitness_false] at hwitness_true
    cases hwitness_true

/-- The transitive closure of individually justified unit steps. -/
inductive UnitPropagation : List Literal → List Literal → Prop
  | refl (assumptions : List Literal) :
      UnitPropagation assumptions assumptions
  | add {assumptions clause unit} :
      UnitStep assumptions clause unit →
      UnitPropagation assumptions (assumptions ++ [unit])
  | trans {initial middle final} :
      UnitPropagation initial middle →
      UnitPropagation middle final →
      UnitPropagation initial final

/-- A conflict is a literal and its complement both occurring in the
propagated assumptions. -/
def HasConflict (assumptions : List Literal) : Prop :=
  ∃ literal, literal ∈ assumptions ∧
    Literal.negate literal ∈ assumptions

/-- A conflict state has no extending Boolean assignment. -/
theorem conflict_excludes_assignment
    (assignment : Nat → Bool) (assumptions : List Literal)
    (hconflict : HasConflict assumptions)
    (hext : Extends assignment assumptions) :
    False := by
  obtain ⟨literal, hpos, hneg⟩ := hconflict
  have hpos_true := hext literal hpos
  have hneg_true := hext (Literal.negate literal) hneg
  rw [eval_negate] at hneg_true
  rw [hpos_true] at hneg_true
  simp at hneg_true

/-- Every model of the initial assumptions and of each propagation-reason
clause extends the final assumptions reached by unit propagation. -/
theorem unitPropagation_sound
    {initial final : List Literal}
    (hprop : UnitPropagation initial final)
    (assignment : Nat → Bool)
    (hext : Extends assignment initial)
    (hclauses : ∀ assumptions clause unit,
      UnitStep assumptions clause unit →
      SatisfiesClause assignment clause) :
    Extends assignment final := by
  induction hprop with
  | refl assumptions =>
      exact hext
  | @add assumptions clause unit hunit =>
      intro literal hliteral
      have hmem : literal ∈ assumptions ∨ literal ∈ [unit] :=
        List.mem_append.mp hliteral
      rcases hmem with hprior | hnew
      · exact hext literal hprior
      · have hunit_eq : literal = unit := by
          simpa using hnew
        subst literal
        exact unitClause_forces_literal assignment assumptions clause unit
          hext hunit (hclauses assumptions clause unit hunit)
  | trans hfirst hsecond ihfirst ihsecond =>
      exact ihsecond assignment (ihfirst assignment hext hclauses) hclauses

/-- If unit propagation reaches a conflict, no assignment satisfies
the initial assumptions and all clauses used as propagation reasons. -/
theorem unitPropagation_conflict_sound
    {initial final : List Literal}
    (hprop : UnitPropagation initial final)
    (hconflict : HasConflict final)
    (assignment : Nat → Bool)
    (hext : Extends assignment initial)
    (hclauses : ∀ assumptions clause unit,
      UnitStep assumptions clause unit →
      SatisfiesClause assignment clause) :
    False := by
  have hfinal := unitPropagation_sound hprop assignment hext hclauses
  exact conflict_excludes_assignment assignment final hconflict hfinal

end IMIA.Complexity.DRAT
