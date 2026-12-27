# D11-R03: semantic trajectory exterior blankness

This increment composes the semantic unique-head frame, the one-step
head-distance stability theorem, and an n-step displacement bound for the
chronological sequence of actual `stepConfig` transitions.

For an initially blank cell q, the module proves preservation after n
semantic transitions when either

- initialHead + n + 1 < q, or
- q < initialHead - n - 1.

The extra one-cell margin accounts for the local three-cell update
neighborhood: a cell must remain strictly outside the head's immediate
left/center/right source neighborhood at every transition.

## Scope

This is an exterior-blankness invariant for the frozen semantic tape model.
It does not yet establish a finite-window no-head-escape theorem, complete
finite/infinite T-step simulation, Boolean circuit unrolling, circuit-size
or uniformity bounds, or any P-vs-NP conclusion.
