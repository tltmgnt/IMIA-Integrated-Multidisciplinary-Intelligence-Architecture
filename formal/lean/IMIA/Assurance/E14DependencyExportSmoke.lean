import IMIA.DependencyExport
import IMIA.Assurance.E14DependencyAuditFixture

/-!
E14 exporter smoke test.

This exercises the existing Lean-side direct-constant exporter against the
controlled fixture. It is intentionally a smoke test only: the current
exporter does not yet claim a complete transitive dependency closure.
-/

#imia_deps IMIA.Assurance.E14Fixture.fixtureTheorem
#imia_deps IMIA.Assurance.E14Fixture.fixtureNoncomputable
