import Mathlib
import IMIA.PvsNP.SingleTapeOneHotEncoding

/-!
# D11-R03: global one-head configuration invariant

This module states the single-head invariant over the unbounded semantic
tape and its exact counterpart over the encoded head-state wires. It proves
that the encoding preserves and reflects this invariant. Preservation by
the transition step is a separate theorem and is not claimed here.
-/

namespace IMIA.PvsNP

/-- A semantic tape configuration has exactly one head marker. -/
def HasExactlyOneHead {Q Γ : Type} (config : TMConfig Q Γ) : Prop :=
  ∃ position state,
    (config position).head = some state ∧
    ∀ other, other ≠ position → (config other).head = none

/-- A wire-encoded tape configuration. -/
abbrev EncodedTMConfig (Q Γ : Type) := ℤ → EncodedTMCell Q Γ

/-- Encode every cell of a semantic tape configuration. -/
def encodeTMConfig {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ] (config : TMConfig Q Γ) :
    EncodedTMConfig Q Γ :=
  fun position => encodeTMCell (config position)

/-- Exactly one head-state wire is active over all tape positions and states. -/
def EncodedHasExactlyOneHead {Q Γ : Type}
    (config : EncodedTMConfig Q Γ) : Prop :=
  ∃ position state,
    (config position).headBits state = true ∧
    ∀ other otherState,
      (config other).headBits otherState = true →
      other = position ∧ otherState = state

/-- Encoding a semantic configuration with exactly one head activates exactly
one encoded head-state wire globally. -/
theorem encodeTMConfig_preserves_exactly_one_head
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (config : TMConfig Q Γ)
    (hunique : HasExactlyOneHead config) :
    EncodedHasExactlyOneHead (encodeTMConfig config) := by
  rcases hunique with ⟨position, state, hactive, hother⟩
  refine ⟨position, state, ?_, ?_⟩
  · simp [encodeTMConfig, encodeTMCell, hactive]
  · intro other otherState hwire
    have hsemantic : (config other).head = some otherState := by
      simpa [encodeTMConfig, encodeTMCell] using hwire
    have hposition : other = position := by
      by_contra hne
      have hnone := hother other hne
      simp [hnone] at hsemantic
    subst other
    have hstate : state = otherState := by
      injection hactive.symm.trans hsemantic with heq
      exact heq.symm
    exact ⟨rfl, hstate.symm⟩

/-- If the encoded configuration has exactly one active head-state wire,
then its semantic configuration has exactly one head marker. -/
theorem encodeTMConfig_reflects_exactly_one_head
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (config : TMConfig Q Γ)
    (hunique : EncodedHasExactlyOneHead (encodeTMConfig config)) :
    HasExactlyOneHead config := by
  rcases hunique with ⟨position, state, hactive, hother⟩
  have hsemantic : (config position).head = some state := by
    simpa [encodeTMConfig, encodeTMCell] using hactive
  refine ⟨position, state, hsemantic, ?_⟩
  intro other hne
  cases hhead : (config other).head with
  | none => rfl
  | some otherState =>
      have hwire : (encodeTMConfig config other).headBits otherState = true := by
        simp [encodeTMConfig, encodeTMCell, hhead]
      obtain ⟨heq, _⟩ := hother other otherState hwire
      exact (hne heq).elim

/-- The semantic and encoded global one-head invariants are equivalent. -/
theorem encodeTMConfig_exactly_one_head_iff
    {Q Γ : Type} [Fintype Q] [Fintype Γ]
    [DecidableEq Q] [DecidableEq Γ]
    (config : TMConfig Q Γ) :
    HasExactlyOneHead config ↔
      EncodedHasExactlyOneHead (encodeTMConfig config) := by
  constructor
  · exact encodeTMConfig_preserves_exactly_one_head config
  · exact encodeTMConfig_reflects_exactly_one_head config

end IMIA.PvsNP
