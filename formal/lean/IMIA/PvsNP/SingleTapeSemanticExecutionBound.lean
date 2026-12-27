import IMIA.PvsNP.SingleTapeSemanticHeadStep

/-!
# D11-R03: displacement along actual semantic executions

A frame packages a tape configuration together with its unique head
position/state witness. Advancing a frame applies the actual global
`stepConfig` transition and derives the next frame's head witness from
semantic head arrival and preservation. Iteration therefore follows
machine semantics rather than an independently supplied movement trace.
-/

namespace IMIA.PvsNP

/-- A semantic configuration together with its unique head witness. -/
structure SemanticHeadFrame (Q Γ : Type) where
  config : TMConfig Q Γ
  position : ℤ
  state : Q
  head_at_position : (config position).head = some state
  no_other_head : ∀ other, other ≠ position →
    (config other).head = none

/-- Advance one frame by the actual semantic transition. -/
noncomputable def advanceSemanticHeadFrame {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (frame : SemanticHeadFrame Q Γ) :
    SemanticHeadFrame Q Γ := by
  let action := δ frame.state (frame.config frame.position).symbol
  let destination := moveHeadPosition action.move frame.position
  have hdestination :
      (stepConfig δ frame.config destination).head =
        some action.nextState := by
    simpa [action, destination] using
      stepConfig_head_at_move_destination δ frame.config
        frame.position frame.state frame.head_at_position
        frame.no_other_head
  have hpreserved :
      HasExactlyOneHead (stepConfig δ frame.config) :=
    stepConfig_preserves_exactly_one_head δ frame.config
      ⟨frame.position, frame.state, frame.head_at_position,
        frame.no_other_head⟩
  let nextPosition := Classical.choose hpreserved
  let nextStateExists :
      ∃ state,
        (stepConfig δ frame.config nextPosition).head = some state ∧
          ∀ other, other ≠ nextPosition →
            (stepConfig δ frame.config other).head = none :=
    Classical.choose_spec hpreserved
  let nextState := Classical.choose nextStateExists
  have hnextSpec := Classical.choose_spec nextStateExists
  have hnext : (stepConfig δ frame.config nextPosition).head =
      some nextState := hnextSpec.1
  have hnextOther : ∀ other, other ≠ nextPosition →
      (stepConfig δ frame.config other).head = none := hnextSpec.2
  have hposition : nextPosition = destination := by
    by_contra hne
    have hne' : destination ≠ nextPosition := by
      intro heq
      exact hne heq.symm
    have hnone := hnextOther destination hne'
    rw [hdestination] at hnone
    cases hnone
  refine
    { config := stepConfig δ frame.config
      position := destination
      state := action.nextState
      head_at_position := hdestination
      no_other_head := ?_ }
  intro other hne
  have h := hnextOther other ?_
  · simpa [hposition] using h
  · intro heq
    apply hne
    calc
      other = nextPosition := heq
      _ = destination := hposition

/-- Repeatedly advance a semantic head frame by actual machine steps. -/
noncomputable def iterateSemanticHeadFrame {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) : ℕ → SemanticHeadFrame Q Γ →
      SemanticHeadFrame Q Γ
  | 0, frame => frame
  | n + 1, frame =>
      iterateSemanticHeadFrame δ n (advanceSemanticHeadFrame δ frame)

/-- After n actual semantic transitions, the unique head remains within
n positions of its initial location. -/
theorem iterateSemanticHeadFrame_displacement_bound
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (n : ℕ)
    (frame : SemanticHeadFrame Q Γ) :
    -(n : ℤ) ≤
        (iterateSemanticHeadFrame δ n frame).position - frame.position ∧
      (iterateSemanticHeadFrame δ n frame).position - frame.position ≤
        (n : ℤ) := by
  induction n generalizing frame with
  | zero =>
      simp [iterateSemanticHeadFrame]
  | succ n ih =>
      let next := advanceSemanticHeadFrame δ frame
      have hstep := moveHeadPosition_displacement
        (δ frame.state (frame.config frame.position).symbol).move
        frame.position
      have htail := ih next
      have hnextpos :
          next.position =
            moveHeadPosition
              (δ frame.state (frame.config frame.position).symbol).move
              frame.position := by
        change (moveHeadPosition
          (δ frame.state (frame.config frame.position).symbol).move
          frame.position) =
          moveHeadPosition
            (δ frame.state (frame.config frame.position).symbol).move
            frame.position
        rfl
      have hdecomp :
          (iterateSemanticHeadFrame δ n next).position - frame.position =
            ((iterateSemanticHeadFrame δ n next).position - next.position) +
              (next.position - frame.position) := by
        ring
      change
        -((n + 1 : ℕ) : ℤ) ≤
            (iterateSemanticHeadFrame δ n next).position - frame.position ∧
          (iterateSemanticHeadFrame δ n next).position - frame.position ≤
            ((n + 1 : ℕ) : ℤ)
      rw [hdecomp, hnextpos]
      constructor <;> omega

/-- The trajectory bound also gives an explicit interval containing the
head after n actual semantic transitions. -/
theorem iterateSemanticHeadFrame_within_margin
    {Q Γ : Type} [Nonempty Q]
    (δ : TMTransition Q Γ) (n : ℕ)
    (frame : SemanticHeadFrame Q Γ) :
    frame.position - n ≤
        (iterateSemanticHeadFrame δ n frame).position ∧
      (iterateSemanticHeadFrame δ n frame).position ≤
        frame.position + n := by
  have h := iterateSemanticHeadFrame_displacement_bound δ n frame
  constructor <;> omega

end IMIA.PvsNP
