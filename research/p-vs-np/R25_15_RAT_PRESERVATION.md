# R25-15 — RAT satisfiability-preservation proof obligation

**Status:** specification and proof decomposition; theorem not yet proved.

## Existing formal foundation

`IMIA.Complexity.DRATRATSoundness` already defines:
- `setPivotAssignment`: flips only the pivot variable to the polarity that satisfies the pivot;
- `ratResolvent`: removes the pivot from the candidate and its complement from each opposing active clause, then concatenates the residuals;
- `RAT`: requires the pivot in the candidate and a RUP resolvent for every active clause containing the complementary pivot;
- `rat_resolvents_satisfied`: every such resolvent is satisfied by every model of the active database.

## Target theorem

For a finite active database `D`, candidate clause `C`, and pivot literal `p`, prove:

`RAT D C p → Satisfiable D → Satisfiable (D ++ [C])`.

This is a one-step addition theorem. It must not be confused with complete DRAT trace soundness.

## Required proof split

1. **Already satisfied candidate:** retain the original satisfying assignment.
2. **Candidate falsified:** because `p ∈ C`, the original assignment falsifies `p`; flip only the variable of `p`.
3. **Opposing database clauses:** for each `E ∈ D` containing `¬p`, use the RUP-entailment theorem to obtain a true literal in `(C \ {p}) ∪ (E \ {¬p})`. Since the original assignment falsifies every literal in `C`, the true witness must come from `E \ {¬p}`. It is not the pivot variable, so the pivot flip preserves its truth.
4. **Non-opposing clauses:** a clause not containing `¬p` remains satisfied after the pivot flip: either it contains `p`, now true, or its original satisfying witness is on another variable and is unchanged.
5. **Conclude:** the flipped assignment satisfies all clauses in `D` and the candidate `C`.

## Critical formalization details

- The proof must preserve the exact list/multiset semantics used by the current `RAT` and `ratResolvent` definitions.
- Membership in `removeLiteral` must explicitly establish both original membership and inequality with the removed literal.
- The proof must handle clauses containing both polarities of the pivot and duplicate literals.
- The proof must not assume that a RUP resolvent is syntactically non-tautological; only its semantic satisfaction under a model of `D` is used.
- The final theorem should be stated over the same `SatisfiesCNF` and `RAT` definitions as the existing modules.

## Eventuality and adversarial cases

| Case | Expected treatment |
|---|---|
| Candidate already satisfied | Keep original assignment |
| Candidate falsified, no opposing clause | Pivot flip directly satisfies candidate and preserves all database clauses |
| Multiple clauses contain complementary pivot | Discharge every clause using its own RUP resolvent |
| Opposing clause has duplicate pivot literals | Filter all occurrences of the complementary pivot; retain multiplicity of other literals |
| Candidate has duplicate pivot literals | Filter all occurrences in the resolvent; candidate itself is satisfied by pivot |
| Clause contains both pivot polarities | It is an opposing clause; resolvent argument still applies |
| Empty residual resolvent | RUP entailment would imply no model of D; incompatible with the assumed satisfying assignment |
| Pivot variable absent from a candidate except by mistaken identity | Prevented by `pivot ∈ candidate`; retain exact `Literal` equality and `varId` reasoning |

## Verification gate

- [ ] Prove the theorem in Lean without `sorry`, new axioms, or untracked classical assumptions beyond the existing Boolean model.
- [ ] Build with `leanprover/lean4:v4.37.1` and the pinned mathlib revision.
- [ ] Run `#print axioms` for the target theorem and dependencies; record the output.
- [ ] Add finite executable counterexample tests for incorrect pivot-flip and resolvent-filter variants.
- [ ] Reproduce from a clean checkout at the exact commit.
- [ ] Only then mark R25-15 complete.

## Scope boundary

Even a successful theorem proves only abstract one-step RAT addition preservation under this formal definition. It does not prove parser correspondence, Rust/C++ implementation refinement, or complete DRAT trace soundness.