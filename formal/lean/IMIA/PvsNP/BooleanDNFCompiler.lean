import Mathlib
import IMIA.PvsNP.BooleanCircuit

/-!
# D11-R03: compile an explicit finite DNF into Boolean formula syntax

The compiler consumes an explicit list of terms, each term being a list of
signed input literals. It produces a formula-tree circuit in the fixed
AND/OR/NOT basis. Correctness is stated against the same explicit list
semantics; enumeration of all satisfying assignments for an arbitrary local
Boolean function is a separate obligation.

Because this is a formula tree, repeated subexpressions are counted repeatedly.
No DAG sharing is assumed.
-/

namespace IMIA.PvsNP

/-- A signed literal refers to one input wire and its required Boolean value. -/
abbrev BoolLiteral (m : ℕ) := Fin m × Bool

/-- A conjunction of circuit formulas, with true as the empty conjunction. -/
def BoolCircuit.andAll {m : ℕ} : List (BoolCircuit m) → BoolCircuit m
  | [] => .const true
  | circuit :: rest => .conj circuit (andAll rest)

/-- A disjunction of circuit formulas, with false as the empty disjunction. -/
def BoolCircuit.orAll {m : ℕ} : List (BoolCircuit m) → BoolCircuit m
  | [] => .const false
  | circuit :: rest => .disj circuit (orAll rest)

/-- Compile one signed input literal. -/
def literalCircuit {m : ℕ} (literal : BoolLiteral m) : BoolCircuit m :=
  if literal.2 then .input literal.1 else .neg (.input literal.1)

/-- Compile one conjunction term into formula-tree syntax. -/
def mintermCircuit {m : ℕ} (term : List (BoolLiteral m)) : BoolCircuit m :=
  BoolCircuit.andAll (term.map literalCircuit)

/-- Compile an explicit list of DNF terms into formula-tree syntax. -/
def compileDNF {m : ℕ} (terms : List (List (BoolLiteral m))) : BoolCircuit m :=
  BoolCircuit.orAll (terms.map mintermCircuit)

/-- The Boolean meaning of a signed literal. -/
def literalSatisfied {m : ℕ} (assignment : BoolAssignment m)
    (literal : BoolLiteral m) : Bool :=
  if literal.2 then assignment literal.1 else !(assignment literal.1)

/-- The Boolean meaning of a conjunction term. -/
def termSatisfied {m : ℕ} (assignment : BoolAssignment m)
    (term : List (BoolLiteral m)) : Bool :=
  term.all (literalSatisfied assignment)

/-- The Boolean meaning of an explicit DNF list. -/
def dnfSatisfied {m : ℕ} (assignment : BoolAssignment m)
    (terms : List (List (BoolLiteral m))) : Bool :=
  terms.any (termSatisfied assignment)

/-- Evaluation of a conjunction fold is the conjunction of its evaluations. -/
theorem BoolCircuit.eval_andAll {m : ℕ}
    (circuits : List (BoolCircuit m)) (assignment : BoolAssignment m) :
    (BoolCircuit.andAll circuits).eval assignment =
      circuits.all (fun circuit => circuit.eval assignment) := by
  induction circuits with
  | nil => rfl
  | cons circuit rest ih =>
      simp [BoolCircuit.andAll, BoolCircuit.eval, ih]

/-- Evaluation of a disjunction fold is the disjunction of its evaluations. -/
theorem BoolCircuit.eval_orAll {m : ℕ}
    (circuits : List (BoolCircuit m)) (assignment : BoolAssignment m) :
    (BoolCircuit.orAll circuits).eval assignment =
      circuits.any (fun circuit => circuit.eval assignment) := by
  induction circuits with
  | nil => rfl
  | cons circuit rest ih =>
      simp [BoolCircuit.orAll, BoolCircuit.eval, ih]

/-- A compiled signed literal evaluates to its intended Boolean predicate. -/
theorem eval_literalCircuit {m : ℕ} (assignment : BoolAssignment m)
    (literal : BoolLiteral m) :
    (literalCircuit literal).eval assignment =
      literalSatisfied assignment literal := by
  rcases literal with ⟨index, positive⟩
  simp [literalCircuit, literalSatisfied, BoolCircuit.eval]

/-- A compiled minterm evaluates exactly as its list of signed literals. -/
theorem eval_mintermCircuit {m : ℕ} (assignment : BoolAssignment m)
    (term : List (BoolLiteral m)) :
    (mintermCircuit term).eval assignment =
      termSatisfied assignment term := by
  simp [mintermCircuit, termSatisfied, BoolCircuit.eval_andAll,
    List.all_map, eval_literalCircuit]

/-- The explicit DNF compiler preserves the semantics of every input term list. -/
theorem eval_compileDNF {m : ℕ} (assignment : BoolAssignment m)
    (terms : List (List (BoolLiteral m))) :
    (compileDNF terms).eval assignment =
      dnfSatisfied assignment terms := by
  simp [compileDNF, dnfSatisfied, BoolCircuit.eval_orAll,
    List.any_map, eval_mintermCircuit]

/-- The formula-tree gate count is bounded by the number of emitted
    conjunction and disjunction nodes plus literal negations. This exact
    structural recurrence is useful for later explicit size accounting. -/
theorem gateCount_andAll_le {m : ℕ} (circuits : List (BoolCircuit m)) :
    (BoolCircuit.andAll circuits).gateCount ≤
      circuits.length + circuits.foldr (fun circuit total =>
        circuit.gateCount + total) 0 := by
  induction circuits with
  | nil => simp [BoolCircuit.andAll, BoolCircuit.gateCount]
  | cons circuit rest ih =>
      simp [BoolCircuit.andAll, BoolCircuit.gateCount, ih]
      omega

/-- Analogous structural bound for disjunction folds. -/
theorem gateCount_orAll_le {m : ℕ} (circuits : List (BoolCircuit m)) :
    (BoolCircuit.orAll circuits).gateCount ≤
      circuits.length + circuits.foldr (fun circuit total =>
        circuit.gateCount + total) 0 := by
  induction circuits with
  | nil => simp [BoolCircuit.orAll, BoolCircuit.gateCount]
  | cons circuit rest ih =>
      simp [BoolCircuit.orAll, BoolCircuit.gateCount, ih]
      omega

end IMIA.PvsNP
