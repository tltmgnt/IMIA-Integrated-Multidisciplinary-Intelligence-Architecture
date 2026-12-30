import IMIA.DependencyExport
import IMIA.Assurance.E14DependencyAuditFixture

/-!
E14 dependency-closure exporter regression test.

The controlled fixture contains a two-edge theorem dependency chain ending
in an explicit axiom. The smoke test requires the exporter to report that
axiom through environment-level transitive traversal, and to distinguish a
noncomputable definition from an axiom.
-/

#imia_deps IMIA.Assurance.E14Fixture.fixtureAxiom
#imia_deps IMIA.Assurance.E14Fixture.fixtureTheorem
#imia_deps IMIA.Assurance.E14Fixture.fixtureQuantified
#imia_deps IMIA.Assurance.E14Fixture.fixtureNoncomputable
