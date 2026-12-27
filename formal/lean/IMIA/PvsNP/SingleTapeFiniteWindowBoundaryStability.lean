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
  have hrightIndex : 1 < width := by omega
  have hlocal := localStepCell_eq_center_of_head_free δ
    blank blank (cells ⟨1, hrightIndex⟩)
    hblank hblank hright
  simpa [finiteWindowStep, finiteWindowLeft, finiteWindowRight,
    hrightIndex, hcenter] using hlocal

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
  have hleftIndex : width - 1 ≠ 0 := by omega
  have hrightBoundary : ¬ (width - 1) + 1 < width := by omega
  have hleft' : (cells ⟨width - 1 - 1, by omega⟩).head = none := by
    simpa only [show width - 2 = width - 1 - 1 by omega] using hleft
  have hlocal := localStepCell_eq_center_of_head_free δ
    (cells ⟨width - 1 - 1, by omega⟩) blank blank
    hleft' hblank hblank
  simpa [finiteWindowStep, finiteWindowLeft, finiteWindowRight,
    hleftIndex, hrightBoundary, hcenter] using hlocal

end IMIA.PvsNP
