import Mathlib
import IMIA.PvsNP.SingleTapeLocalTransition
import IMIA.PvsNP.TruthTableCircuitCompiler
import IMIA.PvsNP.BooleanCircuitSize

/-!
# D11-R03: finite one-hot neighborhood transition circuits

This module constructs a Boolean formula for each Boolean output predicate
of the frozen local transition function. Its input interface is a one-hot
code for an entire three-cell neighborhood, not yet the concatenation of
three per-cell one-hot bundles.

The neighborhood interface is finite for fixed finite Q and Γ. The circuit
is obtained by the existing truth-table DNF compiler. Its explicit bound is
exponential in the neighborhood-code width; since Q and Γ are fixed for a
machine, this is a machine-dependent constant, not a polynomial-in-input-
length claim.

The next bridge must replace the neighborhood one-hot interface by the
three-cell symbol/head wire interface, prove the encoding/decoding map, and
then connect the Boolean outputs to the semantic global step.
-/

namespace IMIA.PvsNP

/-- The semantic cell type is finite whenever its state and alphabet types
    are finite. -/
noncomputable instance instFintypeTMCell {Q Γ : Type}
    [Fintype Q] [Fintype Γ] : Fintype (TMCell Q Γ) :=
  Fintype.ofEquiv (Γ × Option Q)
    { toFun := fun pair => ⟨pair.1, pair.2⟩
      invFun := fun cell => (cell.symbol, cell.head)
      left_inv := by intro pair; rfl
      right_inv := by intro cell; cases cell; rfl }

/-- The three semantic cells read by one local transition. -/
abbrev LocalNeighborhood (Q Γ : Type) :=
  TMCell Q Γ × TMCell Q Γ × TMCell Q Γ

/-- A finite neighborhood has one Boolean input wire in the one-hot code. -/
noncomputable def neighborhoodEquivFin {Q Γ : Type}
    [Fintype Q] [Fintype Γ] :
    LocalNeighborhood Q Γ ≃ Fin (Fintype.card (LocalNeighborhood Q Γ)) :=
  Fintype.equivFin (LocalNeighborhood Q Γ)

/-- Encode one semantic neighborhood as a one-hot Boolean assignment. -/
noncomputable def encodeNeighborhood {Q Γ : Type}
    [Fintype Q] [Fintype Γ]
    (neighborhood : LocalNeighborhood Q Γ) :
    BoolAssignment (Fintype.card (LocalNeighborhood Q Γ)) := by
  classical
  exact fun wire => decide (neighborhoodEquivFin.symm wire = neighborhood)

/-- The Boolean function for an output predicate is the disjunction of the
    active neighborhood wires whose semantic transition output satisfies it. -/
noncomputable def localTransitionOutputFunction {Q Γ : Type}
    [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    BoolAssignment (Fintype.card (LocalNeighborhood Q Γ)) → Bool :=
  fun assignment =>
    ((Finset.univ : Finset (LocalNeighborhood Q Γ)).toList).any fun neighborhood =>
      assignment (neighborhoodEquivFin neighborhood) &&
        output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)

/-- On a valid one-hot neighborhood code, the local output function returns
    exactly the requested predicate of the semantic local transition. -/
theorem localTransitionOutputFunction_encode
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (neighborhood : LocalNeighborhood Q Γ) :
    localTransitionOutputFunction δ output (encodeNeighborhood neighborhood) =
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) := by
  classical
  unfold localTransitionOutputFunction encodeNeighborhood
  rw [Bool.eq_iff_iff]
  simp only [List.any_eq_true, Bool.and_eq_true, decide_eq_true_eq]
  constructor
  · rintro ⟨other, hmem, hwire, houtput⟩
    have _hfinite : other ∈ (Finset.univ : Finset (LocalNeighborhood Q Γ)) :=
      Finset.mem_toList.mp hmem
    have hindex : neighborhoodEquivFin other = neighborhoodEquivFin neighborhood := by
      simpa [neighborhoodEquivFin] using hwire
    have hother : other = neighborhood :=
      neighborhoodEquivFin.injective hindex
    simpa [hother] using houtput
  · intro houtput
    refine ⟨neighborhood, Finset.mem_toList.mpr (Finset.mem_univ _), ?_, houtput⟩
    exact neighborhoodEquivFin.symm_apply_apply neighborhood

/-- Compile the finite local output truth table into a formula-tree circuit. -/
noncomputable def compileLocalTransitionOutput {Q Γ : Type}
    [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    BoolCircuit (Fintype.card (LocalNeighborhood Q Γ)) :=
  compileDNF (satisfyingMinterms (localTransitionOutputFunction δ output))

/-- The compiled local output circuit computes its finite truth-table
    specification on every Boolean assignment. -/
theorem compileLocalTransitionOutput_correct
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (assignment : BoolAssignment (Fintype.card (LocalNeighborhood Q Γ))) :
    (compileLocalTransitionOutput δ output).eval assignment =
      localTransitionOutputFunction δ output assignment := by
  exact compileTruthTableDNF_correct _ _

/-- On a one-hot neighborhood input, the compiled circuit agrees with the
    semantic local transition output predicate. -/
theorem compileLocalTransitionOutput_encode
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (neighborhood : LocalNeighborhood Q Γ) :
    (compileLocalTransitionOutput δ output).eval
        (encodeNeighborhood neighborhood) =
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) := by
  rw [compileLocalTransitionOutput_correct]
  exact localTransitionOutputFunction_encode δ output neighborhood

/-- The formula-tree gate count is bounded by the finite truth-table width.
    This is a bound in |Q| and |Γ|, not a bound for a growing input length. -/
theorem compileLocalTransitionOutput_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    (compileLocalTransitionOutput δ output).gateCount ≤
      (2 * Fintype.card (LocalNeighborhood Q Γ) + 1) *
        2 ^ Fintype.card (LocalNeighborhood Q Γ) := by
  exact compileTruthTableDNF_gateCount_le _

end IMIA.PvsNP
