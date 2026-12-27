import Mathlib
import IMIA.PvsNP.SingleTapeFiniteWindowGlobalCircuitLayer
import IMIA.PvsNP.SingleTapeDirectCellCircuit

/-!
# D11-R03: aggregate gate-count bound for the global finite-window layer

The local transition circuit is compiled from a truth table over the fixed
three-cell interface. Its formula-tree gate count is bounded by
(2 * inputWidth + 1) * 2^inputWidth. The finite-window adapter substitutes
only global input wires and Boolean constants, each of gate count zero, so
substitution preserves the local formula gate count exactly.

There are width * (|Γ| + |Q|) output coordinates. Summing the same local
bound over those outputs gives the explicit aggregate one-layer bound below.
For fixed finite machine alphabets this is linear in the finite-window width,
with a machine-dependent constant. It is not yet a time-unrolled simulation
or a uniform polynomial-time theorem.
-/

namespace IMIA.PvsNP

/-- The explicit truth-table formula bound for one local output bit. -/
def finiteWindowLocalGateBound {Q Γ : Type}
    [Fintype Q] [Fintype Γ] :=
  (2 * Fintype.card (PerCellWire Q Γ) + 1) *
    2 ^ Fintype.card (PerCellWire Q Γ)

/-- Substitution by circuits with no logical gates preserves the exact
formula-tree gate count. -/
theorem BoolCircuit.substitute_gateCount_eq_of_replacements_zero
    {m n : ℕ} (circuit : BoolCircuit m)
    (replacements : Fin m → BoolCircuit n)
    (hzero : ∀ wire, (replacements wire).gateCount = 0) :
    (BoolCircuit.substitute circuit replacements).gateCount =
      circuit.gateCount := by
  induction circuit with
  | input wire =>
      simpa [BoolCircuit.substitute, BoolCircuit.gateCount] using hzero wire
  | const value =>
      rfl
  | neg inner ih =>
      simp [BoolCircuit.substitute, BoolCircuit.gateCount, ih]
  | conj left right ihLeft ihRight =>
      simp [BoolCircuit.substitute, BoolCircuit.gateCount,
        ihLeft, ihRight]
  | disj left right ihLeft ihRight =>
      simp [BoolCircuit.substitute, BoolCircuit.gateCount,
        ihLeft, ihRight]

/-- Every finite-window adapter replacement is either an input wire or a
Boolean constant, and therefore has zero logical gate count. -/
theorem finiteWindowWireReplacements_gateCount_zero
    {width : ℕ} {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool) :
    ∀ localIndex,
      (finiteWindowWireReplacements wireMap boundaryValue localIndex).gateCount = 0 := by
  intro localIndex
  unfold finiteWindowWireReplacements
  cases hmap : wireMap (perCellWireEquivFin.symm localIndex) <;>
    simp [hmap, BoolCircuit.gateCount]

/-- Each compiled local cell-output formula obeys the fixed truth-table
bound, independently of the selected symbol/head output coordinate. -/
theorem compileLocalCellOutput_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (wire : CellOutputWire Q Γ) :
    (compileLocalCellOutput δ wire).gateCount ≤
      finiteWindowLocalGateBound (Q := Q) (Γ := Γ) := by
  simpa [compileLocalCellOutput, finiteWindowLocalGateBound] using
    (compileDirectPerCellTransitionOutput_gateCount_le
      δ (cellOutputBit wire))

/-- Substituting the concrete finite-window wiring preserves the local
formula gate count exactly: no replacement contributes a new gate. -/
theorem compileFiniteWindowGlobalOutput_gateCount_eq
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (output : FiniteWindowWire width Q Γ) :
    (compileFiniteWindowGlobalOutput width δ blank output).gateCount =
      (compileLocalCellOutput δ output.2).gateCount := by
  unfold compileFiniteWindowGlobalOutput
  exact BoolCircuit.substitute_gateCount_eq_of_replacements_zero
    (compileLocalCellOutput δ output.2)
    (finiteWindowWireReplacements
      (finiteWindowSymbolWireMap width output.1)
      (finiteWindowBlankBoundaryValue blank))
    (finiteWindowWireReplacements_gateCount_zero
      (finiteWindowSymbolWireMap width output.1)
      (finiteWindowBlankBoundaryValue blank))

/-- Every output formula in the assembled global layer has the same
machine-dependent truth-table upper bound. -/
theorem compileFiniteWindowGlobalOutput_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (output : FiniteWindowWire width Q Γ) :
    (compileFiniteWindowGlobalOutput width δ blank output).gateCount ≤
      finiteWindowLocalGateBound (Q := Q) (Γ := Γ) := by
  rw [compileFiniteWindowGlobalOutput_gateCount_eq]
  exact compileLocalCellOutput_gateCount_le δ output.2

/-- Aggregate gate-count bound for the complete synchronous finite-window
circuit layer. The factor is the exact number of symbol/head output wires;
the second factor is the local truth-table formula bound. -/
theorem compileFiniteWindowGlobalCircuitLayer_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ) :
    (compileFiniteWindowGlobalCircuitLayer width δ blank).gateCount ≤
      Fintype.card (FiniteWindowWire width Q Γ) *
        finiteWindowLocalGateBound (Q := Q) (Γ := Γ) := by
  unfold CircuitLayer.gateCount
  calc
    (∑ index : Fin (Fintype.card (FiniteWindowWire width Q Γ)),
        ((compileFiniteWindowGlobalCircuitLayer width δ blank).outputs
          index).gateCount)
      ≤ ∑ _index : Fin (Fintype.card (FiniteWindowWire width Q Γ)),
          finiteWindowLocalGateBound (Q := Q) (Γ := Γ) := by
            apply Finset.sum_le_sum
            intro index _hindex
            rw [compileFiniteWindowGlobalCircuitLayer]
            exact compileFiniteWindowGlobalOutput_gateCount_le
              width δ blank
              ((finiteWindowWireEquivFin width Q Γ).symm index)
    _ = Fintype.card (FiniteWindowWire width Q Γ) *
          finiteWindowLocalGateBound (Q := Q) (Γ := Γ) := by
            simp

end IMIA.PvsNP
