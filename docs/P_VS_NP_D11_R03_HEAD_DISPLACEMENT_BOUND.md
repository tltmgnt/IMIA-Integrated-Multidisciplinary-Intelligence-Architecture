# D11-R03: finite head-displacement bound

## Result

The Lean module `SingleTapeHeadDisplacementBound.lean` defines the position
update for the three permitted single-tape head movements and proves that each
move changes the position by at most one. For an explicit list of (k)
movements, `applyHeadMoves_displacement_bound` proves

[
-k \le p_k-p_0 \le k.
]

Consequently, a window extending (k) cells to either side of the initial
head position contains the final head position after any such trace of at
most (k) moves.

## Exact scope

This is an arithmetic theorem about a finite movement trace. It does not yet
construct that trace from repeated applications of `stepConfig`, prove that
the finite-window transition agrees with the infinite-tape transition, or
establish that boundary cells remain semantically faithful. Those are the
next proof obligations.

No circuit-size, uniformity, or P-vs-NP conclusion follows from this lemma.
