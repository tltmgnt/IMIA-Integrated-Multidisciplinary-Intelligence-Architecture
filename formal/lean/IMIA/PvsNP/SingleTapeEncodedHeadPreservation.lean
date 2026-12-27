import IMIA.PvsNP.SingleTapeGlobalHeadInvariant
import IMIA.PvsNP.SingleTapeHeadPreservation

/-!
# D11-R03: encoded head invariant under semantic transitions

This module composes the semantic exactly-one-head preservation theorem
with the encoding equivalence. It establishes preservation of the global
one-hot head invariant for encoded semantic configurations. It does not
claim that a Boolean circuit layer implements the transition.
-/

namespace IMIA.PvsNP

/-- A semantic transition preserves the encoded exactly-one-head invariant. -/
theorem encodeTMConfig_step_preserves_exactly_one_head
    {Q Γ : Type} [Nonempty Q] [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ)
    (hunique : HasExactlyOneHead config) :
    EncodedHasExactlyOneHead
      (encodeTMConfig (stepConfig δ config)) := by
  apply encodeTMConfig_preserves_exactly_one_head
  exact stepConfig_preserves_exactly_one_head δ config hunique

/-- The encoded semantic transition has exactly one active position/state
wire, with the active state located at the semantic successor head. -/
theorem encodeTMConfig_step_head_witness
    {Q Γ : Type} [Nonempty Q] [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (δ : TMTransition Q Γ) (config : TMConfig Q Γ)
    (hunique : HasExactlyOneHead config) :
    ∃ position state,
      (encodeTMConfig (stepConfig δ config) position).headBits state = true ∧
      ∀ other otherState,
        (encodeTMConfig (stepConfig δ config) other).headBits otherState = true →
        other = position ∧ otherState = state := by
  exact encodeTMConfig_step_preserves_exactly_one_head δ config hunique

end IMIA.PvsNP
