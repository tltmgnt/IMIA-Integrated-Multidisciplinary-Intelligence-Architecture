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

/-- A component bundle matches a semantic cell exactly when it is the
    canonical symbol/head one-hot encoding of that cell. -/
noncomputable def cellBundleMatches {Q Γ : Type}
    [Fintype Q] [Fintype Γ] [DecidableEq Q] [DecidableEq Γ]
    (bundle : EncodedTMCell Q Γ) (cell : TMCell Q Γ) : Bool :=
  decide (bundle.symbolBits = (encodeTMCell cell).symbolBits) &&
    decide (bundle.headBits = (encodeTMCell cell).headBits)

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
  simp [localBundleToNeighborhoodAssignment, localBundleMatches,
    cellBundleMatches, encodeLocalNeighborhood, encodeNeighborhood,
    neighborhoodEquivFin]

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
