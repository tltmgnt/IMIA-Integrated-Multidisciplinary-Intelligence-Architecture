import IMIA.PvsNP.SingleTapeFiniteWindow

/-!
# D11-R03: finite-window restriction bridge

The finite-window update agrees exactly with the infinite-tape semantic
update at every strict interior cell when the finite layer is the restriction
of the infinite configuration. This is the local correspondence needed for
a later shrinking-interior induction and boundary-safety theorem.
-/

namespace IMIA.PvsNP

/-- Restrict an integer-indexed tape configuration to a finite window whose
leftmost coordinate is `origin`. -/
def finiteWindowSlice {Q Γ : Type} (origin : ℤ)
    (config : TMConfig Q Γ) (width : ℕ) :
    Fin width → TMCell Q Γ :=
  fun position => config (origin + (position.val : ℤ))

/-- At a strict interior position, the finite-window update of the exact
restriction equals the infinite-tape semantic update at the corresponding
integer coordinate. -/
theorem finiteWindowStep_slice_eq_stepConfig
    {Q Γ : Type} (width : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (config : TMConfig Q Γ) (position : Fin width)
    (hleft : position.val ≠ 0)
    (hright : position.val + 1 < width) :
    finiteWindowStep width δ blank
      (finiteWindowSlice origin config width) position =
        stepConfig δ config (origin + (position.val : ℤ)) := by
  rw [finiteWindowStep_interior width δ blank
    (finiteWindowSlice origin config width) position hleft hright]
  rw [stepConfig_is_local]
  have hleftCoord :
      origin + ((position.val - 1 : ℕ) : ℤ) =
        origin + (position.val : ℤ) - 1 := by omega
  have hrightCoord :
      origin + ((position.val + 1 : ℕ) : ℤ) =
        origin + (position.val : ℤ) + 1 := by omega
  simp only [finiteWindowSlice]
  rw [hleftCoord, hrightCoord]

/-- The strict-interior correspondence does not depend on the designated
blank padding value: the boundary cells are not read by this update. -/
theorem finiteWindowStep_slice_eq_stepConfig_of_any_blank
    {Q Γ : Type} (width : ℕ) (origin : ℤ)
    (δ : TMTransition Q Γ) (blank₁ blank₂ : TMCell Q Γ)
    (config : TMConfig Q Γ) (position : Fin width)
    (hleft : position.val ≠ 0)
    (hright : position.val + 1 < width) :
    finiteWindowStep width δ blank₁
      (finiteWindowSlice origin config width) position =
    finiteWindowStep width δ blank₂
      (finiteWindowSlice origin config width) position := by
  rw [finiteWindowStep_slice_eq_stepConfig width origin δ blank₁
    config position hleft hright]
  rw [finiteWindowStep_slice_eq_stepConfig width origin δ blank₂
    config position hleft hright]

end IMIA.PvsNP
