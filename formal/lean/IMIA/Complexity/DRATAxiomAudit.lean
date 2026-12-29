import IMIA.Complexity.DRATSequenceSoundness
import IMIA.Complexity.DRATConcreteRecordBridge

/-
Declaration-level axiom inventory for the R25 abstract DRAT sequence and
typed-record transition theorems. CI retains this output for the exact commit.

This audit reports Lean's declared axioms; it does not prove byte-level DRAT
parser correctness, external-format conformance, or checker refinement.
-/

#print axioms IMIA.Complexity.DRAT.dratStep_preserves_satisfiability
#print axioms IMIA.Complexity.DRAT.dratSequence_preserves_satisfiability
#print axioms IMIA.Complexity.DRAT.concreteRecordTransition_refines_dratStep
#print axioms IMIA.Complexity.DRAT.concreteRecordTransition_preserves_satisfiability
