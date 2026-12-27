import IMIA.PvsNP.SingleTapeFiniteWindow
import IMIA.PvsNP.SingleTapeBoundaryLocalStability

/-!
# D11-R03: finite-window boundary stability

The finite-window transition pads a missing exterior neighbor with a
designated blank cell. If the boundary center and its one in-window
neighbor are head-free, the boundary output remains the center blank.
These are one-layer boundary lemmas; they do not alone establish a
multi-layer finite/infinite configuration correspondence.
-/

namespace IMIA.PvsNP

/-- The left boundary remains blank when its center and the first
in-window neighbor are head-free and the padding cell is head-free. -/
theorem finiteWindowStep_preserves_blank_left_boundary
    {Q Γ : Type} (width : ℕ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ)
    (hwidth : 2 ≤ width)
    (hblank : blank.head = none)
    (hcenter : cells ⟨0, by omega⟩ = blank)
    (hright : (cells ⟨1, by omega⟩).head = none) :
    finiteWindowStep width δ blank cells ⟨0, by omega⟩ = blank := by
  have hlocal := localStepCell_eq_center_of_head_free δ
    blank (cells ⟨0, by omega⟩) (cells ⟨1, by omega⟩)
    hblank (by simpa [hcenter] using hblank) hright
  simpa [finiteWindowStep, finiteWindowLeft, finiteWindowRight, hwidth] using hlocal

/-- The right boundary remains blank when its center and the last
in-window neighbor are head-free and the padding cell is head-free. -/
theorem finiteWindowStep_preserves_blank_right_boundary
    {Q Γ : Type} (width : ℕ)
    (δ : TMTransition Q Γ) (blank : TMCell Q Γ)
    (cells : Fin width → TMCell Q Γ)
    (hwidth : 2 ≤ width)
    (hblank : blank.head = none)
    (hcenter : cells ⟨width - 1, by omega⟩ = blank)
    (hleft : (cells ⟨width - 2, by omega⟩).head = none) :
    finiteWindowStep width δ blank cells ⟨width - 1, by omega⟩ = blank := by
  have hlocal := localStepCell_eq_center_of_head_free δ
    (cells ⟨width - 2, by omega⟩) (cells ⟨width - 1, by omega⟩) blank
    hleft (by simpa [hcenter] using hblank) hblank
  simpa [finiteWindowStep, finiteWindowLeft, finiteWindowRight, hwidth] using hlocal

end IMIA.PvsNP
