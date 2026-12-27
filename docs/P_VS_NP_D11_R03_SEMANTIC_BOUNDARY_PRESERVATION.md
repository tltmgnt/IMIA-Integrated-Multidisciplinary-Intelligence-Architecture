# D11-R03: semantic head separation protects finite-window boundaries

## Result

This increment connects the finite-window boundary rule to the unique-head
semantic frame. It proves symmetric left- and right-boundary preservation
lemmas under explicit assumptions:

- the boundary center and its adjacent in-window cell agree with the
  corresponding infinite-tape semantic cells;
- the designated padding cell and boundary center are blank/head-free;
- the unique semantic head lies strictly beyond the two-cell boundary
  neighborhood.

The proof transfers head-freeness through the supplied cell equalities and
applies the established three-cell local stability theorem.

## Why this matters

PR #940 isolated the one-step boundary rule with explicit head-free
hypotheses. This increment shows how those hypotheses can be discharged
from the semantic unique-head witness, provided the finite and infinite
layers already agree on the boundary neighborhood.

## Scope

This is still a conditional one-step lemma. It does not establish the
required layer agreement, its induction over time, or full finite/infinite
trajectory correspondence. It does not prove circuit correctness,
uniformity, polynomial circuit size, or any P-vs-NP conclusion.
