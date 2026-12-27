import Mathlib
import IMIA.PvsNP.LocalBooleanDNF

/-!
# D11-R03: explicit Boolean circuit syntax

This module introduces an explicit formula-tree circuit language with input
wires, constant sources, NOT gates, AND gates, and OR gates. Its evaluator
defines the semantics and its size function counts logical gates.

This is a foundational representation only. It does not yet compile the
truth-table DNF from LocalBooleanDNF into this syntax, prove a polynomial
size bound for that compilation, encode a Turing-machine transition table,
or establish configuration correspondence/uniformity.
-/

namespace IMIA.PvsNP

/-- Boolean formula circuits over a fixed finite input interface. -/
inductive BoolCircuit (m : ℕ) : Type
  | input : Fin m → BoolCircuit m
  | const : Bool → BoolCircuit m
  | neg : BoolCircuit m → BoolCircuit m
  | conj : BoolCircuit m → BoolCircuit m → BoolCircuit m
  | disj : BoolCircuit m → BoolCircuit m → BoolCircuit m
  deriving DecidableEq, Repr

/-- Interpret a circuit on a Boolean input assignment. -/
def BoolCircuit.eval {m : ℕ} : BoolCircuit m → BoolAssignment m → Bool
  | .input i, assignment => assignment i
  | .const value, _assignment => value
  | .neg circuit, assignment => !(circuit.eval assignment)
  | .conj left right, assignment =>
      left.eval assignment && right.eval assignment
  | .disj left right, assignment =>
      left.eval assignment || right.eval assignment

/-- Count logical gates; input and constant sources are not gates. -/
def BoolCircuit.gateCount {m : ℕ} : BoolCircuit m → ℕ
  | .input _ => 0
  | .const _ => 0
  | .neg circuit => circuit.gateCount + 1
  | .conj left right => left.gateCount + right.gateCount + 1
  | .disj left right => left.gateCount + right.gateCount + 1

/-- Circuit evaluation respects pointwise equality of input assignments. -/
theorem BoolCircuit.eval_congr {m : ℕ} (circuit : BoolCircuit m)
    {left right : BoolAssignment m}
    (h : ∀ i, left i = right i) :
    circuit.eval left = circuit.eval right := by
  induction circuit with
  | input i =>
      simpa [BoolCircuit.eval] using h i
  | const value =>
      rfl
  | neg circuit ih =>
      simp [BoolCircuit.eval, ih h]
  | conj leftCircuit rightCircuit leftIh rightIh =>
      simp [BoolCircuit.eval, leftIh h, rightIh h]
  | disj leftCircuit rightCircuit leftIh rightIh =>
      simp [BoolCircuit.eval, leftIh h, rightIh h]

/-- Every circuit has a nonnegative logical gate count. -/
theorem BoolCircuit.gateCount_nonnegative {m : ℕ}
    (circuit : BoolCircuit m) :
    0 ≤ circuit.gateCount := by
  exact Nat.zero_le _

end IMIA.PvsNP
