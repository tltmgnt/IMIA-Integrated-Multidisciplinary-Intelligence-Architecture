import IMIA.PvsNP.SingleTapeHeadOutputCharacterization

/-!
# D11-R03: exclusivity of incoming head markers

A configuration with exactly one semantic head cannot send head markers
into two distinct output positions. This isolates the global uniqueness
obligation from the local firstHead priority convention.
-/

namespace IMIA.PvsNP

/-- A directional incoming marker is present exactly when its source cell
contains a head marker. The direction controls the state value, not whether
the source is occupied. -/
theorem incomingHead_ne_none_iff_source_head_ne_none
    {Q Γ : Type} (δ : TMTransition Q Γ) (source : TMCell Q Γ)
    (direction : HeadMove) :
    incomingHead δ source direction ≠ none ↔ source.head ≠ none := by
  cases h : source.head <;> simp [incomingHead, h]

/-- Under the global exactly-one-head invariant, two distinct source cells
cannot both contribute incoming markers to the same local output. -/
theorem incomingHead_exclusive_of_exactly_one_head
    {Q Γ : Type} (δ : TMTransition Q Γ)
    (config : TMConfig Q Γ) (position : ℤ)
    (hunique : HasExactlyOneHead config) :
    ¬ (incomingHead δ (config (position - 1)) .right ≠ none ∧
       incomingHead δ (config position) .stay ≠ none) ∧
    ¬ (incomingHead δ (config position) .stay ≠ none ∧
       incomingHead δ (config (position + 1)) .left ≠ none) ∧
    ¬ (incomingHead δ (config (position - 1)) .right ≠ none ∧
       incomingHead δ (config (position + 1)) .left ≠ none) := by
  rcases hunique with ⟨headPosition, headState, hhead, hother⟩
  have hleft : config (position - 1) |>.head ≠ none := by
    intro hnone
    have : (config (position - 1)).head = none := hnone
    exact (by
      have h := incomingHead_ne_none_iff_source_head_ne_none δ
        (config (position - 1)) .right
      exact (h.2 (by simpa using this)))
  have hcenter : (config position).head ≠ none := by
    intro hnone
    have h := incomingHead_ne_none_iff_source_head_ne_none δ
      (config position) .stay
    exact h.2 (by simpa using hnone)
  have hright : (config (position + 1)).head ≠ none := by
    intro hnone
    have h := incomingHead_ne_none_iff_source_head_ne_none δ
      (config (position + 1)) .left
    exact h.2 (by simpa using hnone)
  have hleftCenter : position - 1 ≠ position := by omega
  have hcenterRight : position ≠ position + 1 := by omega
  have hleftRight : position - 1 ≠ position + 1 := by omega
  constructor
  · rintro ⟨_, _⟩
    have hleftOther := hother (position - 1) (by omega)
    have hcenterOther := hother position (by omega)
    have hleftNone : (config (position - 1)).head = none :=
      hleftOther
    exact hleft hleftNone
  constructor
  · rintro ⟨_, _⟩
    have hcenterOther := hother position (by omega)
    have hcenterNone : (config position).head = none := hcenterOther
    exact hcenter hcenterNone
  · rintro ⟨_, _⟩
    have hleftOther := hother (position - 1) (by omega)
    have hleftNone : (config (position - 1)).head = none := hleftOther
    exact hleft hleftNone

end IMIA.PvsNP
