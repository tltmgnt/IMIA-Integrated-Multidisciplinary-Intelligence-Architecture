import IMIA.PvsNP.SingleTapeFiniteWindowCircuitUnrolling
import IMIA.PvsNP.SingleTapeInitialClearanceCorrespondence

/-!
# D11-R04.1: boundary-safe finite-window circuit transfer

Compose the execution-indexed head-displacement/clearance theorem with the
finite-window circuit-unrolling theorem. The result states that, under
explicit initial slice, blank-boundary, and horizon-clearance hypotheses,
the generated finite-window circuit network agrees with the intended
semantic machine configuration restricted to the selected window.

This is a finite-horizon theorem. It does not establish a uniform
machine-to-circuit generator, a serialized bit-cost bound, or a
P-versus-NP conclusion.
-/

namespace IMIA.PvsNP

/-- The circuit network for the declared horizon returns the canonical
one-hot encoding of the actual semantic configuration restricted to the
finite window, provided the initial head has sufficient clearance from
both boundaries.

The left and right clearance inequalities are stated in the same integer
coordinate convention as `finiteWindowSlice`; the margins are deliberately
asymmetric because the left boundary uses a two-cell neighborhood and the
right boundary's indexing convention differs by one cell.
-/
theorem runFiniteWindowCircuitLayers_eq_encode_semantic_slice_of_initial_clearance
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ] [Nonempty Q]
    (width horizon : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (initial : Fin width → TMCell Q Γ)
    (frame : SemanticHeadFrame Q Γ)
    (hwidth : 3 ≤ width)
    (hblank : blank.head = none)
    (hinitial : ∀ position,
      initial position = finiteWindowSlice origin frame.config width position)
    (hleftBlank : initial ⟨0, by omega⟩ = blank)
    (hrightBlank : initial ⟨width - 1, by omega⟩ = blank)
    (hleftClear : origin + (horizon : ℤ) + 2 ≤ frame.position)
    (hrightClear : frame.position + (horizon : ℤ) + 1 <
      origin + (width : ℤ) - 3) :
    runCircuitLayers
        (compileFiniteWindowCircuitLayers width horizon δ blank)
        (encodeFiniteWindowAssignment width initial) =
      encodeFiniteWindowAssignment width
        (fun position =>
          finiteWindowSlice origin
            (iterateSemanticHeadFrameForward δ horizon frame).config
            width position) := by
  have hwindow :=
    iterateFiniteWindow_eq_semantic_restriction_of_initial_clearance
      width horizon origin δ blank initial frame hwidth hblank hinitial
      hleftBlank hrightBlank hleftClear hrightClear horizon (by omega)
  rw [runFiniteWindowCircuitLayers_eq_encode_iterate
    width horizon δ blank hblank initial]
  congr 1
  funext position
  exact hwindow.1 position

/-- The circuit network preserves the declared layered gate bound while
computing the semantic slice established above. -/
theorem runFiniteWindowCircuitLayers_semantic_slice_gateCount_le
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (width horizon : ℕ) (δ : TMTransition Q Γ) (blank : TMCell Q Γ) :
    circuitLayersGateCount
        (compileFiniteWindowCircuitLayers width horizon δ blank) ≤
      horizon *
        (Fintype.card (FiniteWindowWire width Q Γ) *
          finiteWindowLocalGateBound (Q := Q) (Γ := Γ)) :=
  compileFiniteWindowCircuitLayers_gateCount_le width horizon δ blank

end IMIA.PvsNP
