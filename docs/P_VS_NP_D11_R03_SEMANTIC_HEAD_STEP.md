# D11-R03: semantic head-step displacement

## Result

`SingleTapeSemanticHeadStep.lean` connects the transition table to the
head-position arithmetic from PR #932.

Given a configuration with exactly one head at position (p), in state (q),
the theorem `stepConfig_head_at_move_destination` proves that the next
semantic configuration contains the next-state marker at the position
selected by the actual transition action:

- left: (p-1)
- stay: (p)
- right: (p+1)

The proof uses the three local arrival theorems and the global unique-head
hypothesis to exclude competing source markers.

`stepConfig_head_displacement_at_most_one` exposes the corresponding
one-cell displacement bound for the same transition action.

## Scope

This is a one-step semantic bridge. It does not yet induct over an arbitrary
run, prove finite/infinite tape equivalence, or show that boundary padding
preserves a T-step computation. The finite-window safety theorem remains
open. No circuit-size, uniformity, or P-vs-NP conclusion follows.
