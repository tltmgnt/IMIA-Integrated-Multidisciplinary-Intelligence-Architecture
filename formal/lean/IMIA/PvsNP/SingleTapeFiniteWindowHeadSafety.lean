import IMIA.PvsNP.SingleTapeTrajectoryExteriorBlankness

/-!
# D11-R03: finite-window head safety

An n-step semantic displacement bound gives a direct no-head-escape
condition for a finite tape window. With a one-cell safety margin in
addition to the horizon, the unique head remains strictly interior at
every time up to the horizon.
-/

namespace IMIA.PvsNP

/-- If the initial head has horizon+1 cells of clearance at both window
boundaries, then after any number of transitions up to the horizon the
unique semantic head remains strictly inside the finite window. The window
is represented by integer coordinates [origin, origin + width). -/
theorem iterateSemanticHeadFrameForward_head_stays_strictly_in_window
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ)
    (horizon n width : ℕ) (origin : ℤ)
    (frame : SemanticHeadFrame Q Γ)
    (hleft : origin + (horizon : ℤ) + 1 ≤ frame.position)
    (hright : frame.position + (horizon : ℤ) + 1 <
      origin + (width : ℤ))
    (hn : n ≤ horizon) :
    origin < (iterateSemanticHeadFrameForward δ n frame).position ∧
      (iterateSemanticHeadFrameForward δ n frame).position + 1 <
        origin + (width : ℤ) := by
  have hdisp :=
    iterateSemanticHeadFrameForward_displacement_bound δ n frame
  constructor <;> omega

/-- The previous result is a no-head-escape statement for every prefix
length bounded by the declared execution horizon. -/
theorem iterateSemanticHeadFrameForward_no_head_escape
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ)
    (horizon width : ℕ) (origin : ℤ)
    (frame : SemanticHeadFrame Q Γ)
    (hleft : origin + (horizon : ℤ) + 1 ≤ frame.position)
    (hright : frame.position + (horizon : ℤ) + 1 <
      origin + (width : ℤ)) :
    ∀ n ≤ horizon,
      origin < (iterateSemanticHeadFrameForward δ n frame).position ∧
        (iterateSemanticHeadFrameForward δ n frame).position + 1 <
          origin + (width : ℤ) := by
  intro n hn
  exact iterateSemanticHeadFrameForward_head_stays_strictly_in_window
    δ horizon n width origin frame hleft hright hn

end IMIA.PvsNP
