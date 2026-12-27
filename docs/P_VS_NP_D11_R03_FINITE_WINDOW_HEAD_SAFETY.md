# D11-R03: finite-window head safety

This increment derives a finite-window no-head-escape condition from the
semantic trajectory displacement theorem.

For a window represented by integer coordinates [origin, origin + width),
if the initial head has at least horizon+1 cells of clearance from both
ends, then every semantic head position through the declared horizon is
strictly interior: the head coordinate is greater than origin and its
right neighbor is still below origin+width.

The result applies to every prefix length n ≤ horizon and follows from
the actual semantic head-frame trajectory.

## Scope

This proves head-position safety under an explicit initial-margin
assumption. It does not yet prove that every finite-window tape cell agrees
with the infinite tape at every layer, nor does it establish the complete
finite/infinite T-step correspondence, Boolean circuit correctness,
uniform circuit generation, polynomial size, or any P-vs-NP conclusion.
