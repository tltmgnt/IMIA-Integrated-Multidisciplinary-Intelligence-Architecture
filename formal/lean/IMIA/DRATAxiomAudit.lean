import IMIA.Complexity.DRATRATSoundness

/-!
# DRAT RAT theorem axiom audit

This declaration-level audit exposes the transitive Lean axioms used by the
one-step RAT satisfiability-preservation theorem. CI rejects `sorryAx`.
The report is retained as evidence; this check does not claim full DRAT
sequence soundness or a concrete solver refinement.
-/

#print axioms IMIA.Complexity.DRAT.rat_addition_preserves_satisfiability
