import IMIA.PvsNP.SingleTapeHeadOutputCharacterization
import IMIA.PvsNP.SingleTapeGlobalHeadInvariant

/-!
# D11-R03: exclusivity of incoming head markers

A configuration with exactly one semantic head cannot send head markers
into two distinct output positions. This isolates the global uniqueness
obligation from the local firstHead priority convention.
-/

namespace IMIA.PvsNP

/-- A directional incoming marker can only be present when its source cell
contains a head marker. The converse requires the transition to move in the
requested direction and is therefore intentionally not asserted. -/
theorem incomingHead_ne_none_implies_source_head_ne_none
    {Q Γ : Type} (δ : TMTransition Q Γ) (source : TMCell Q Γ)
    (direction : HeadMove) :
    incomingHead δ source direction ≠ none → source.head ≠ none := by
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
  constructor
  · rintro ⟨hleft, hcenter⟩
    have hleftHead :=
      incomingHead_ne_none_implies_source_head_ne_none δ
        (config (position - 1)) .right hleft
    have hcenterHead :=
      incomingHead_ne_none_implies_source_head_ne_none δ
        (config position) .stay hcenter
    by_cases hpos : position - 1 = headPosition
    · subst headPosition
      exact hcenterHead (hother position (by omega))
    · exact hleftHead (hother (position - 1) hpos)
  constructor
  · rintro ⟨hcenter, hright⟩
    have hcenterHead :=
      incomingHead_ne_none_implies_source_head_ne_none δ
        (config position) .stay hcenter
    have hrightHead :=
      incomingHead_ne_none_implies_source_head_ne_none δ
        (config (position + 1)) .left hright
    by_cases hpos : position = headPosition
    · subst headPosition
      exact hrightHead (hother (position + 1) (by omega))
    · exact hcenterHead (hother position hpos)
  · rintro ⟨hleft, hright⟩
    have hleftHead :=
      incomingHead_ne_none_implies_source_head_ne_none δ
        (config (position - 1)) .right hleft
    have hrightHead :=
      incomingHead_ne_none_implies_source_head_ne_none δ
        (config (position + 1)) .left hright
    by_cases hpos : position - 1 = headPosition
    · subst headPosition
      exact hrightHead (hother (position + 1) (by omega))
    · exact hleftHead (hother (position - 1) hpos)

end IMIA.PvsNP
