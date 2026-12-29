import IMIA.Complexity.DRATSequenceSoundness

/-
# R25-16 typed-record to abstract-step bridge

This module formalizes the semantic boundary after syntax decoding. A typed
record carries an operation kind, an ordered clause, and source-line
provenance. A record transition is admitted only when its operation has the
corresponding semantic justification against the active database.

This is not a byte parser and does not prove that Rust's decoder produces
these Lean values. That parser-refinement obligation remains separate.
-/

namespace IMIA.Complexity.DRAT

/-- The operation tag emitted by the bounded typed-record decoder. -/
inductive ConcreteRecordKind where
  | add
  | removeActive
  deriving DecidableEq, Repr

/-- Typed parser output, represented over the formal literal type. -/
structure ConcreteDRATRecord where
  kind : ConcreteRecordKind
  clause : List Literal
  sourceLine : Nat
  deriving Repr

/-- A concrete typed record may update the abstract database only when its
operation is semantically justified. Additions may be justified by RUP or
RAT; deletion requires an active matching clause. -/
inductive ConcreteRecordTransition
    (database : List (List Literal))
    (record : ConcreteDRATRecord) :
    List (List Literal) → Prop
  | rupAdd
      (hkind : record.kind = .add)
      (hrup : RUP database record.clause) :
      ConcreteRecordTransition database record
        (database ++ [record.clause])
  | ratAdd
      (hkind : record.kind = .add)
      (hrat : ∃ pivot, RAT database record.clause pivot) :
      ConcreteRecordTransition database record
        (database ++ [record.clause])
  | removeClause
      (hkind : record.kind = .removeActive)
      (hactive : record.clause ∈ database) :
      ConcreteRecordTransition database record
        (deleteFirstClause record.clause database)

/-- Every semantically admitted typed-record transition is an abstract
DRAT step. This theorem is the formal record-to-step simulation boundary. -/
theorem concreteRecordTransition_refines_dratStep
    {database next : List (List Literal)}
    {record : ConcreteDRATRecord}
    (htransition : ConcreteRecordTransition database record next) :
    DRATStep database next := by
  cases htransition with
  | rupAdd _ hrup =>
      exact DRATStep.rup hrup
  | ratAdd _ hrat =>
      rcases hrat with ⟨pivot, hpivot⟩
      exact DRATStep.rat hpivot
  | removeClause _ hactive =>
      exact DRATStep.deletion hactive

/-- Satisfiability preservation for every admitted typed-record transition,
inherited from the abstract DRAT-step theorem. -/
theorem concreteRecordTransition_preserves_satisfiability
    {database next : List (List Literal)}
    {record : ConcreteDRATRecord}
    (htransition : ConcreteRecordTransition database record next) :
    (∃ assignment, SatisfiesCNF assignment database) →
      (∃ assignment, SatisfiesCNF assignment next) :=
  dratStep_preserves_satisfiability
    (concreteRecordTransition_refines_dratStep htransition)

end IMIA.Complexity.DRAT
