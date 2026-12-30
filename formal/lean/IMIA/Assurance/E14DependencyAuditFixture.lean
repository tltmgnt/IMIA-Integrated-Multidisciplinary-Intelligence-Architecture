/-!
E14 controlled fixture.

This file is intentionally not imported by the production IMIA root module.
The explicit axiom exists only to test whether Lean's own environment-level
axiom report exposes a transitive dependency. It is not a research assumption
or an accepted production theorem.
-/

namespace IMIA.Assurance.E14Fixture

axiom fixtureAxiom : True

theorem fixtureIntermediate : True := fixtureAxiom

theorem fixtureTheorem : True := fixtureIntermediate

/-- A quantified proposition exercises binder/type pretty-print capture. -/
theorem fixtureQuantified (n : Nat) : n = n := rfl

/-- A noncomputable declaration is a separate classification from an axiom. -/
noncomputable def fixtureNoncomputable : Nat := 1

#print axioms fixtureTheorem
#print axioms fixtureNoncomputable

end IMIA.Assurance.E14Fixture
