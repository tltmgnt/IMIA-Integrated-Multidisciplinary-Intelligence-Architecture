import Mathlib
import IMIA.PvsNP.SingleTapeOneHotEncoding
import IMIA.PvsNP.SingleTapeLocalTransitionCircuit

/-!
# D11-R03: per-cell one-hot neighborhood interface

This module bridges three separate symbol/head one-hot cell bundles to the
finite one-hot semantic-neighborhood interface used by the local transition
circuit compiler. The bridge is exact on bundles produced by encoding a
semantic neighborhood. It does not yet compile the six wire families
directly into a gate-level circuit.
-/

namespace IMIA.PvsNP

/-- A triple of independent per-cell symbol/head one-hot bundles. -/
structure EncodedLocalNeighborhood (Q Γ : Type) where
  left : EncodedTMCell Q Γ
  center : EncodedTMCell Q Γ
  right : EncodedTMCell Q Γ

/-- Encode the three semantic cells independently, preserving the three
    symbol/head wire bundles rather than collapsing them into one code. -/
def encodeLocalNeighborhood {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (neighborhood : LocalNeighborhood Q Γ) : EncodedLocalNeighborhood Q Γ :=
  ⟨encodeTMCell neighborhood.1,
    encodeTMCell neighborhood.2.1,
    encodeTMCell neighborhood.2.2⟩

/-- The three component bundles all satisfy their per-cell one-hot
    invariants. -/
theorem encodeLocalNeighborhood_valid {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (neighborhood : LocalNeighborhood Q Γ) :
    (encodeLocalNeighborhood neighborhood).left.Valid ∧
    (encodeLocalNeighborhood neighborhood).center.Valid ∧
    (encodeLocalNeighborhood neighborhood).right.Valid := by
  exact ⟨encodeTMCell_valid _, encodeTMCell_valid _, encodeTMCell_valid _⟩

/-- The canonical one-hot encoding is injective: its symbol and
    head wire families determine the semantic cell. -/
theorem encodeTMCell_injective {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ] :
    Function.Injective (@encodeTMCell Q Γ _ _ _ _) := by
  intro a b h
  have hs := congrArg EncodedTMCell.symbolBits h
  have hh := congrArg EncodedTMCell.headBits h
  cases a with
  | mk aSymbol aHead =>
    cases b with
    | mk bSymbol bHead =>
      change (fun symbol : Γ => decide (aSymbol = symbol)) =
        (fun symbol : Γ => decide (bSymbol = symbol)) at hs
      change (fun state : Q => decide (aHead = some state)) =
        (fun state : Q => decide (bHead = some state)) at hh
      have hsymbol := congrFun hs aSymbol
      have hsymbolEq : bSymbol = aSymbol :=
        of_decide_eq_true (by simpa using hsymbol.symm)
      have hheadEq : aHead = bHead := by
        cases aHead with
        | none =>
          cases bHead with
          | none => rfl
          | some state =>
            have hstate := congrFun hh state
            simp at hstate
        | some state =>
          have hstate := congrFun hh state
          have hb : bHead = some state :=
            of_decide_eq_true (by simpa using hstate.symm)
          rw [hb]
      subst bSymbol
      subst bHead
      rfl

/-- Equality of canonical one-hot encodings is equivalent to equality
    of the represented semantic cells. -/
theorem encodeTMCell_eq_iff {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (a b : TMCell Q Γ) :
    encodeTMCell a = encodeTMCell b ↔ a = b :=
  ⟨fun h => encodeTMCell_injective h, congrArg encodeTMCell⟩

/-- A component bundle matches a semantic cell exactly when it is the
    canonical symbol/head one-hot encoding of that cell. -/
noncomputable def cellBundleMatches {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (bundle : EncodedTMCell Q Γ) (cell : TMCell Q Γ) : Bool := by
  classical
  exact decide (bundle = encodeTMCell cell)

/-- The per-cell bundle tuple matches a semantic neighborhood componentwise. -/
noncomputable def localBundleMatches {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (bundle : EncodedLocalNeighborhood Q Γ)
    (neighborhood : LocalNeighborhood Q Γ) : Bool :=
  cellBundleMatches bundle.left neighborhood.1 &&
    cellBundleMatches bundle.center neighborhood.2.1 &&
    cellBundleMatches bundle.right neighborhood.2.2

/-- Convert a per-cell bundle tuple to the finite one-hot neighborhood
    assignment consumed by the already-verified local output compiler. -/
noncomputable def localBundleToNeighborhoodAssignment {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (bundle : EncodedLocalNeighborhood Q Γ) :
    BoolAssignment (Fintype.card (LocalNeighborhood Q Γ)) := by
  classical
  exact fun wire =>
    localBundleMatches bundle (neighborhoodEquivFin.symm wire)

/-- Canonical per-cell encoding reconstructs exactly the existing
    one-hot semantic-neighborhood assignment. -/
theorem encodeLocalNeighborhood_to_assignment {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (neighborhood : LocalNeighborhood Q Γ) :
    localBundleToNeighborhoodAssignment (encodeLocalNeighborhood neighborhood) =
      encodeNeighborhood neighborhood := by
  classical
  funext wire
  apply Bool.eq_iff_iff.mpr
  simp [localBundleToNeighborhoodAssignment, localBundleMatches,
    cellBundleMatches, encodeLocalNeighborhood, encodeNeighborhood,
    neighborhoodEquivFin, encodeTMCell_eq_iff, decide_eq_true_eq,
    Prod.ext_iff]
  constructor
  · rintro ⟨⟨hLeft, hCenter⟩, hRight⟩
    exact ⟨hLeft.symm, hCenter.symm, hRight.symm⟩
  · rintro ⟨hLeft, hCenter, hRight⟩
    exact ⟨⟨hLeft.symm, hCenter.symm⟩, hRight.symm⟩

/-- The compiled local transition circuit can be fed by the separate
    per-cell one-hot bundles through the proved neighborhood adapter. -/
theorem compileLocalTransitionOutput_perCellBundle
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (output : TMCell Q Γ → Bool)
    (neighborhood : LocalNeighborhood Q Γ) :
    (compileLocalTransitionOutput δ output).eval
      (localBundleToNeighborhoodAssignment (encodeLocalNeighborhood neighborhood)) =
      output (localStepCell δ neighborhood.1 neighborhood.2.1 neighborhood.2.2) := by
  rw [encodeLocalNeighborhood_to_assignment]
  exact compileLocalTransitionOutput_encode δ output neighborhood

end IMIA.PvsNP
