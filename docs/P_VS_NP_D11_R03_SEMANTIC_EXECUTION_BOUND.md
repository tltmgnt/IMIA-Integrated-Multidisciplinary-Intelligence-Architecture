# D11-R03: head displacement over actual semantic executions

## Result

`SingleTapeSemanticExecutionBound.lean` lifts the one-step semantic head
destination theorem into an iterated execution bound.

`SemanticHeadFrame` packages a tape configuration with a witnessed unique
head position and state. `advanceSemanticHeadFrame` applies the actual
`stepConfig` transition, obtains the next head destination from
`stepConfig_head_at_move_destination`, and uses global one-head preservation
to construct the next frame. It does not accept an independent movement
trace or assume a destination equation from the caller.

`iterateSemanticHeadFrame` performs repeated semantic advances.
`iterateSemanticHeadFrame_displacement_bound` proves that after n such
transitions the unique head is within n integer positions of its initial
position. `iterateSemanticHeadFrame_within_margin` states the corresponding
closed interval.

## Scope and limitations

This is a trajectory bound for the frozen two-way-infinite-tape semantic
model and its exact-one-head invariant. It is not yet a finite-window /
infinite-tape simulation theorem. It does not establish that the finite
boundary padding agrees with the infinite tape, that all tape symbols in a
chosen window are preserved, or that a Boolean circuit layer sequence
simulates the machine for T steps.

No circuit-size, uniformity, polynomial-time reduction, P-versus-NP, or
unrestricted complexity conclusion follows from this lemma alone.
