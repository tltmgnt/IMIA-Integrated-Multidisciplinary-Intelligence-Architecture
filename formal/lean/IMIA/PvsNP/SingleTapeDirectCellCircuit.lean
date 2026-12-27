import Mathlib
import IMIA.PvsNP.SingleTapeNeighborhoodBundle
import IMIA.PvsNP.TruthTableCircuitCompiler

/-!
# D11-R03: direct Boolean interface for three per-cell wire bundles

Unlike the finite-neighborhood-code circuit, this module's inputs are the
actual symbol/head one-hot wires for the left, center, and right cells.
A complete assignment is accepted only when it is exactly the canonical
encoding of a semantic neighborhood. Invalid or noncanonical wire patterns
therefore produce false (fail-closed behavior).

The finite truth-table compiler then compiles this direct-interface Boolean
function. Its size is a constant for a fixed finite machine interface, but
the bound is exponential in the number of per-cell wires. This is not yet a
polynomial-in-input-length machine simulation theorem.
-/

namespace IMIA.PvsNP

/-- A raw input wire identifies a cell position and either a symbol or
    head-state coordinate. -/
abbrev PerCellWire (Q Γ : Type) := (Fin 3 × Γ) ⊕ (Fin 3 × Q)

/-- Select the semantic cell at one of the three neighborhood positions. -/
def neighborhoodCell {Q Γ : Type}
    (neighborhood : LocalNeighborhood Q Γ) (position : Fin 3) : TMCell Q Γ :=
  if position = 0 then neighborhood.1
  else if position = 1 then neighborhood.2.1
  else neighborhood.2.2

/-- Finite input-wire indexing for the three independent cell bundles. -/
noncomputable def perCellWireEquivFin {Q Γ : Type}
    [Fintype Q] [Fintype Γ] :
    PerCellWire Q Γ ≃ Fin (Fintype.card (PerCellWire Q Γ)) :=
  Fintype.equivFin (PerCellWire Q Γ)

/-- Canonical raw wire assignment for three independent per-cell bundles. -/
noncomputable def encodePerCellNeighborhood {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (neighborhood : LocalNeighborhood Q Γ) :
    BoolAssignment (Fintype.card (PerCellWire Q Γ)) :=
  fun index =>
    match perCellWireEquivFin.symm index with
    | Sum.inl (position, symbol) =>
        decide ((neighborhoodCell neighborhood position).symbol = symbol)
    | Sum.inr (position, state) =>
        decide ((neighborhoodCell neighborhood position).head = some state)

/-- A raw assignment matches a semantic neighborhood only if every raw
    per-cell wire equals its canonical one-hot value. -/
noncomputable def perCellAssignmentMatches {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (assignment : BoolAssignment (Fintype.card (PerCellWire Q Γ)))
    (neighborhood : LocalNeighborhood Q Γ) : Bool :=
  decide (assignment = encodePerCellNeighborhood neighborhood)

/-- The direct per-cell Boolean transition specification. Invalid wire
    assignments match no semantic neighborhood and return false. -/
noncomputable def directPerCellTransitionOutputFunction {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    BoolAssignment (Fintype.card (PerCellWire Q Γ)) → Bool :=
  fun assignment =>
    ((Finset.univ : Finset (LocalNeighborhood Q Γ)).toList).any fun neighborhood =>
      perCellAssignmentMatches assignment neighborhood &&
        output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2)

/-- Compile the direct per-cell truth table into Boolean formula syntax. -/
noncomputable def compileDirectPerCellTransitionOutput {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    BoolCircuit (Fintype.card (PerCellWire Q Γ)) :=
  compileDNF
    (satisfyingMinterms (directPerCellTransitionOutputFunction δ output))

/-- The compiled direct-interface circuit computes its complete truth-table
    specification on every raw assignment, including invalid assignments. -/
theorem compileDirectPerCellTransitionOutput_correct {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (assignment : BoolAssignment (Fintype.card (PerCellWire Q Γ))) :
    (compileDirectPerCellTransitionOutput δ output).eval assignment =
      directPerCellTransitionOutputFunction δ output assignment := by
  exact compileTruthTableDNF_correct _ _

/-- Canonical per-cell assignments are accepted by their own neighborhood
    matcher. -/
theorem perCellAssignmentMatches_encode {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (neighborhood : LocalNeighborhood Q Γ) :
    perCellAssignmentMatches (encodePerCellNeighborhood neighborhood) neighborhood = true := by
  simp [perCellAssignmentMatches]

/-- The direct truth-table specification agrees with the semantic local
    transition on every canonically encoded neighborhood. -/
theorem directPerCellTransitionOutputFunction_encode {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (neighborhood : LocalNeighborhood Q Γ) :
    directPerCellTransitionOutputFunction δ output
      (encodePerCellNeighborhood neighborhood) =
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) := by
  classical
  unfold directPerCellTransitionOutputFunction
  rw [Bool.eq_iff_iff]
  simp only [List.any_eq_true, Bool.and_eq_true, decide_eq_true_eq]
  constructor
  · rintro ⟨other, hmem, hmatch, houtput⟩
    have hencoded :
        encodePerCellNeighborhood neighborhood =
          encodePerCellNeighborhood other :=
      of_decide_eq_true hmatch
    have cell_eq :
        ∀ (a b : TMCell Q Γ),
          (∀ symbol, decide (a.symbol = symbol) = decide (b.symbol = symbol)) →
          (∀ state, decide (a.head = some state) = decide (b.head = some state)) →
          a = b := by
      intro a b hsymbols hheads
      cases a with
      | mk aSymbol aHead =>
        cases b with
        | mk bSymbol bHead =>
          have hsymbol : bSymbol = aSymbol := by
            have h := hsymbols aSymbol
            simpa using (of_decide_eq_true (by simpa using h.symm))
          have hhead : aHead = bHead := by
            cases aHead with
            | none =>
              cases bHead with
              | none => rfl
              | some q =>
                have h := hheads q
                simp at h
            | some q =>
              cases bHead with
              | none =>
                have h := hheads q
                simp at h
              | some r =>
                have hqr : q = r := by
                  have h := hheads q
                  simpa using (of_decide_eq_true (by simpa using h))
                subst r
                rfl
          subst bSymbol
          subst bHead
          rfl
    have hleft : neighborhood.1 = other.1 := by
      apply cell_eq
      · intro symbol
        have hwire := congrFun hencoded
          (perCellWireEquivFin (Sum.inl ((0 : Fin 3), symbol)))
        simpa [encodePerCellNeighborhood, neighborhoodCell] using hwire
      · intro state
        have hwire := congrFun hencoded
          (perCellWireEquivFin (Sum.inr ((0 : Fin 3), state)))
        simpa [encodePerCellNeighborhood, neighborhoodCell] using hwire
    have hcenter : neighborhood.2.1 = other.2.1 := by
      apply cell_eq
      · intro symbol
        have hwire := congrFun hencoded
          (perCellWireEquivFin (Sum.inl ((1 : Fin 3), symbol)))
        simpa [encodePerCellNeighborhood, neighborhoodCell] using hwire
      · intro state
        have hwire := congrFun hencoded
          (perCellWireEquivFin (Sum.inr ((1 : Fin 3), state)))
        simpa [encodePerCellNeighborhood, neighborhoodCell] using hwire
    have hright : neighborhood.2.2 = other.2.2 := by
      apply cell_eq
      · intro symbol
        have hwire := congrFun hencoded
          (perCellWireEquivFin (Sum.inl ((2 : Fin 3), symbol)))
        simpa [encodePerCellNeighborhood, neighborhoodCell] using hwire
      · intro state
        have hwire := congrFun hencoded
          (perCellWireEquivFin (Sum.inr ((2 : Fin 3), state)))
        simpa [encodePerCellNeighborhood, neighborhoodCell] using hwire
    have hneighborhood : neighborhood = other := by
      apply Prod.ext
      · exact Prod.ext hleft hcenter
      · exact hright
    subst other
    exact houtput
  · intro houtput
    refine ⟨neighborhood, Finset.mem_toList.mpr (Finset.mem_univ _), ?_, houtput⟩
    exact perCellAssignmentMatches_encode neighborhood

/-- The direct per-cell circuit computes the semantic local output when
    fed the three canonical symbol/head one-hot bundles. -/
theorem compileDirectPerCellTransitionOutput_encode {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (neighborhood : LocalNeighborhood Q Γ) :
    (compileDirectPerCellTransitionOutput δ output).eval
      (encodePerCellNeighborhood neighborhood) =
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) := by
  rw [compileDirectPerCellTransitionOutput_correct]
  exact directPerCellTransitionOutputFunction_encode δ output neighborhood

/-- The direct compiler's formula-tree size has the standard finite
    truth-table bound. This is exponential in the number of raw wires. -/
theorem compileDirectPerCellTransitionOutput_gateCount_le {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool) :
    (compileDirectPerCellTransitionOutput δ output).gateCount ≤
      (2 * Fintype.card (PerCellWire Q Γ) + 1) *
        2 ^ Fintype.card (PerCellWire Q Γ) := by
  exact compileTruthTableDNF_gateCount_le _
  
end IMIA.PvsNP
