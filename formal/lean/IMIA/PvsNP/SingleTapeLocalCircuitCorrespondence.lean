import Mathlib
import IMIA.PvsNP.SingleTapeSparseTransitionCircuit

/-!
# D11-R03: local Boolean circuit / semantic transition correspondence

For every output symbol or head-state wire, instantiate the direct
three-cell circuit with the corresponding semantic output predicate.
On canonical one-hot input bundles, the circuit output equals the matching
wire of the semantic localStepCell result. Since stepConfig is definitionally
the same local rule at each tape position, this gives a per-position
one-step circuit correspondence for valid encoded configurations.

This is a semantic family of circuits indexed by output wire and tape
position. It does not yet construct a single finite circuit for an entire
unbounded tape, unroll multiple time layers, or prove a uniform circuit
generator or polynomial size in input length.
-/

namespace IMIA.PvsNP

/-- An output wire is either a tape-symbol wire or a head-state wire. -/
abbrev CellOutputWire (Q Γ : Type) := Γ ⊕ Q

/-- Read one canonical output bit from a semantic tape cell. -/
def cellOutputBit {Q Γ : Type} [DecidableEq Q] [DecidableEq Γ]
    (wire : CellOutputWire Q Γ) (cell : TMCell Q Γ) : Bool :=
  match wire with
  | Sum.inl symbol => decide (cell.symbol = symbol)
  | Sum.inr state => decide (cell.head = some state)

/-- Compile one output bit of the local transition directly from the
    three per-cell symbol/head input bundles. -/
noncomputable def compileLocalCellOutput {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (wire : CellOutputWire Q Γ) :
    BoolCircuit (Fintype.card (PerCellWire Q Γ)) :=
  compileSparseLocalTransitionOutput δ (cellOutputBit wire)

/-- The compiled output bit agrees with the semantic local transition on
    every canonically encoded three-cell neighborhood. -/
theorem compileLocalCellOutput_encode {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (wire : CellOutputWire Q Γ)
    (neighborhood : LocalNeighborhood Q Γ) :
    (compileLocalCellOutput δ wire).eval
      (encodePerCellNeighborhood neighborhood) =
      cellOutputBit wire
        (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) := by
  rw [compileLocalCellOutput, compileSparseLocalTransitionOutput_correct]
  exact directPerCellTransitionOutputFunction_encode δ (cellOutputBit wire) neighborhood

/-- At any tape position, the local circuit's output bit equals the
    corresponding bit of the global semantic one-step configuration. -/
theorem compileLocalCellOutput_stepConfig {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ) (position : ℤ)
    (wire : CellOutputWire Q Γ) :
    (compileLocalCellOutput δ wire).eval
      (encodePerCellNeighborhood
        (config (position - 1), config position, config (position + 1))) =
      cellOutputBit wire (stepConfig δ config position) := by
  rw [stepConfig_is_local]
  exact compileLocalCellOutput_encode δ wire
    (config (position - 1), config position, config (position + 1))

/-- Every output bit produced by the local circuit family is exactly the
    corresponding symbol/head wire of the semantic updated cell. -/
theorem compileLocalCellOutput_eq_encodedCellBit {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (wire : CellOutputWire Q Γ)
    (neighborhood : LocalNeighborhood Q Γ) :
    (compileLocalCellOutput δ wire).eval
      (encodePerCellNeighborhood neighborhood) =
      match wire with
      | Sum.inl symbol =>
          (encodeTMCell
            (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)).symbolBits symbol
      | Sum.inr state =>
          (encodeTMCell
            (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)).headBits state := by
  rw [compileLocalCellOutput_encode]
  cases wire <;> simp [cellOutputBit, encodeTMCell]

end IMIA.PvsNP
