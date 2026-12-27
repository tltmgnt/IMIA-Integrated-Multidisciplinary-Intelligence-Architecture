import Mathlib
import IMIA.PvsNP.SingleTapeFiniteWindowGlobalCircuitLayerSize

/-!
# D11-R05: explicit-index finite-window circuit generator

This module isolates the executable part of the construction from arbitrary
finite-type enumeration. The caller supplies explicit equivalences from
local and global wire types to Fin indices, together with a finite family of
already-compiled local output circuits. The generator itself uses only
computable pattern matching, substitution, and List.replicate.

Consequently it is uniform in the window width and time horizon relative to
those explicit encodings and the supplied fixed-machine local circuit
family. Constructing that local family from a machine description, and
charging its generation cost, remain separate obligations.
-/

namespace IMIA.PvsNP

/-- Replace a local input wire by its explicit global wire index, or by the
specified constant when the local source lies outside the finite window. -/
def explicitFiniteWindowWireReplacements
    {width m n : ℕ} {Q Γ : Type} [DecidableEq Γ]
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool) :
    Fin m → BoolCircuit n :=
  fun index =>
    match wireMap (localIndex.symm index) with
    | some globalWire => BoolCircuit.input (globalIndex globalWire)
    | none => BoolCircuit.const (boundaryValue (localIndex.symm index))

/-- The Boolean assignment seen by a local circuit under the same explicit
wire indexing, source map, and boundary constants. -/
def explicitFiniteWindowLocalAssignment
    {width m n : ℕ} {Q Γ : Type} [DecidableEq Γ]
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool)
    (globalAssignment : BoolAssignment n) : BoolAssignment m :=
  fun index =>
    match wireMap (localIndex.symm index) with
    | some globalWire => globalAssignment (globalIndex globalWire)
    | none => boundaryValue (localIndex.symm index)

/-- Explicit-index substitution is semantically exact, including boundary
wires replaced by constants. -/
theorem explicitFiniteWindowSubstitution_eval
    {width m n : ℕ} {Q Γ : Type}
    (localCircuit : BoolCircuit m)
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool)
    (globalAssignment : BoolAssignment n) :
    (BoolCircuit.substitute localCircuit
      (explicitFiniteWindowWireReplacements localIndex globalIndex
        wireMap boundaryValue)).eval globalAssignment =
    localCircuit.eval
      (explicitFiniteWindowLocalAssignment localIndex globalIndex
        wireMap boundaryValue globalAssignment) := by
  rw [BoolCircuit.eval_substitute]
  apply BoolCircuit.eval_congr
  intro index
  cases hmap : wireMap (localIndex.symm index) <;>
    simp [explicitFiniteWindowWireReplacements,
      explicitFiniteWindowLocalAssignment, hmap, BoolCircuit.eval]

/-- Explicit-index substitution adds no logical gates because every
replacement is either one input wire or a constant source. -/
theorem explicitFiniteWindowSubstitution_gateCount_eq
    {width m n : ℕ} {Q Γ : Type}
    (localCircuit : BoolCircuit m)
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (wireMap : PerCellWire Q Γ → Option (FiniteWindowWire width Q Γ))
    (boundaryValue : PerCellWire Q Γ → Bool) :
    (BoolCircuit.substitute localCircuit
      (explicitFiniteWindowWireReplacements localIndex globalIndex
        wireMap boundaryValue)).gateCount = localCircuit.gateCount := by
  apply BoolCircuit.substitute_gateCount_eq_of_replacements_zero
  intro index
  cases hmap : wireMap (localIndex.symm index) <;>
    simp [explicitFiniteWindowWireReplacements, hmap, BoolCircuit.gateCount]

/-- Generate one global synchronous layer from a supplied family of local
output circuits and explicit finite wire enumerations. -/
def generateFiniteWindowCircuitLayer
    {width m n : ℕ} {Q Γ : Type} [DecidableEq Γ]
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ) : CircuitLayer n where
  outputs := fun index =>
    let output := globalIndex.symm index
    BoolCircuit.substitute (localOutputs output.2)
      (explicitFiniteWindowWireReplacements localIndex globalIndex
        (finiteWindowSymbolWireMap width output.1)
        (finiteWindowBlankBoundaryValue blank))

/-- Every generated output evaluates as its supplied local circuit on the
explicitly induced local assignment. -/
theorem generateFiniteWindowCircuitLayer_eval
    {width m n : ℕ} {Q Γ : Type} [DecidableEq Γ]
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ)
    (assignment : BoolAssignment n) (index : Fin n) :
    (generateFiniteWindowCircuitLayer localIndex globalIndex
      localOutputs blank).eval assignment index =
    (localOutputs (globalIndex.symm index).2).eval
      (explicitFiniteWindowLocalAssignment localIndex globalIndex
        (finiteWindowSymbolWireMap width (globalIndex.symm index).1)
        (finiteWindowBlankBoundaryValue blank) assignment) := by
  exact explicitFiniteWindowSubstitution_eval
    (localOutputs (globalIndex.symm index).2)
    localIndex globalIndex
    (finiteWindowSymbolWireMap width (globalIndex.symm index).1)
    (finiteWindowBlankBoundaryValue blank) assignment

/-- The generated layer's gate count is exactly the sum of the supplied
local output circuit gate counts, one for each global output coordinate. -/
theorem generateFiniteWindowCircuitLayer_gateCount_eq
    {width m n : ℕ} {Q Γ : Type} [DecidableEq Γ]
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ) :
    (generateFiniteWindowCircuitLayer localIndex globalIndex
      localOutputs blank).gateCount =
    ∑ index : Fin n, (localOutputs (globalIndex.symm index).2).gateCount := by
  unfold CircuitLayer.gateCount
  apply Finset.sum_congr rfl
  intro index _hindex
  exact explicitFiniteWindowSubstitution_gateCount_eq
    (localOutputs (globalIndex.symm index).2)
    localIndex globalIndex
    (finiteWindowSymbolWireMap width (globalIndex.symm index).1)
    (finiteWindowBlankBoundaryValue blank)

/-- If each supplied local output circuit has at most B gates, the generated
global layer has at most n * B gates. -/
theorem generateFiniteWindowCircuitLayer_gateCount_le
    {width m n B : ℕ} {Q Γ : Type}
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ)
    (hbound : ∀ output, (localOutputs output).gateCount ≤ B) :
    (generateFiniteWindowCircuitLayer localIndex globalIndex
      localOutputs blank).gateCount ≤ n * B := by
  rw [generateFiniteWindowCircuitLayer_gateCount_eq]
  calc
    (∑ index : Fin n, (localOutputs (globalIndex.symm index).2).gateCount)
        ≤ ∑ _index : Fin n, B := by
            apply Finset.sum_le_sum
            intro index _hindex
            exact hbound _
    _ = n * B := by simp

/-- Generate the finite-horizon network by repeating the same explicit
global layer. -/
def generateFiniteWindowCircuitNetwork
    {width m n : ℕ} {Q Γ : Type}
    (horizon : ℕ)
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ) : List (CircuitLayer n) :=
  List.replicate horizon
    (generateFiniteWindowCircuitLayer localIndex globalIndex
      localOutputs blank)

/-- The explicit network generator emits exactly one layer per time step. -/
theorem generateFiniteWindowCircuitNetwork_length
    {width m n : ℕ} {Q Γ : Type}
    (horizon : ℕ)
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ) :
    (generateFiniteWindowCircuitNetwork horizon localIndex globalIndex
      localOutputs blank).length = horizon := by
  simp [generateFiniteWindowCircuitNetwork]

/-- The layered network gate count is at most horizon times the global
wire count times the fixed local-output gate bound. -/
theorem generateFiniteWindowCircuitNetwork_gateCount_le
    {width m n B : ℕ} {Q Γ : Type}
    (horizon : ℕ)
    (localIndex : PerCellWire Q Γ ≃ Fin m)
    (globalIndex : FiniteWindowWire width Q Γ ≃ Fin n)
    (localOutputs : (Γ ⊕ Q) → BoolCircuit m)
    (blank : TMCell Q Γ)
    (hbound : ∀ output, (localOutputs output).gateCount ≤ B) :
    circuitLayersGateCount
      (generateFiniteWindowCircuitNetwork horizon localIndex globalIndex
        localOutputs blank) ≤ horizon * (n * B) := by
  induction horizon with
  | zero =>
      simp [generateFiniteWindowCircuitNetwork, circuitLayersGateCount]
  | succ horizon ih =>
      simp only [generateFiniteWindowCircuitNetwork, List.replicate_succ,
        circuitLayersGateCount, List.map_cons, List.sum_cons]
      have hlayer := generateFiniteWindowCircuitLayer_gateCount_le
        localIndex globalIndex localOutputs blank hbound
      calc
        (generateFiniteWindowCircuitLayer localIndex globalIndex
            localOutputs blank).gateCount +
            circuitLayersGateCount
              (generateFiniteWindowCircuitNetwork horizon localIndex
                globalIndex localOutputs blank)
            ≤ n * B + horizon * (n * B) := Nat.add_le_add hlayer ih
        _ = (horizon + 1) * (n * B) := by omega

end IMIA.PvsNP
