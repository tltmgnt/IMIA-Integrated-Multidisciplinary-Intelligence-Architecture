"""Synthetic tests for hypothesis evolution and contradiction handling."""
import unittest
from dataclasses import replace

from imia.hypothesis_evolution import (
    add_hypothesis, add_hypothesis_evidence, assess_hypothesis_evolution,
    create_hypothesis_registry, validate_hypothesis_evolution_report,
    validate_hypothesis_registry,
)

H = "a" * 64
S = "b" * 64
E1 = "c" * 64
E2 = "d" * 64


class HypothesisEvolutionTests(unittest.TestCase):
    def setUp(self):
        self.registry = create_hypothesis_registry("registry-1")
        self.registry = add_hypothesis(
            self.registry, hypothesis_id="h1", problem_id="riemann",
            statement_id="RH-v1", statement_version=1, statement_sha256=H,
            source_sha256=S, candidate_id="candidate-1",
            text="A proposed intermediate lemma.",
        )
        self.binding = {"RH-v1": (1, H, S)}

    def test_create_empty_registry(self):
        self.assertEqual(self.registry.hypotheses, ())

    def test_add_hypothesis(self):
        self.assertEqual(self.registry.hypotheses[0].hypothesis_id, "h1")
        validate_hypothesis_registry(self.registry)

    def test_supporting_evidence_marks_supported(self):
        r = add_hypothesis_evidence(self.registry, evidence_id="e1",
            hypothesis_id="h1", polarity="SUPPORTS", evidence_kind="symbolic",
            evidence_sha256=E1, description="A supporting derivation.")
        report = assess_hypothesis_evolution("r1", r, self.binding)
        self.assertEqual(report.assessments[0].state, "SUPPORTED")

    def test_contradicting_evidence_marks_challenged(self):
        r = add_hypothesis_evidence(self.registry, evidence_id="e1",
            hypothesis_id="h1", polarity="CONTRADICTS", evidence_kind="counterexample",
            evidence_sha256=E1, description="A candidate counterexample.")
        self.assertEqual(assess_hypothesis_evolution("r1", r, self.binding).assessments[0].state, "CHALLENGED")

    def test_conflicting_evidence_is_inconclusive(self):
        r = add_hypothesis_evidence(self.registry, evidence_id="e1",
            hypothesis_id="h1", polarity="SUPPORTS", evidence_kind="proof_sketch",
            evidence_sha256=E1, description="Support.")
        r = add_hypothesis_evidence(r, evidence_id="e2", hypothesis_id="h1",
            polarity="CONTRADICTS", evidence_kind="counterexample",
            evidence_sha256=E2, description="Contradiction.")
        a = assess_hypothesis_evolution("r1", r, self.binding).assessments[0]
        self.assertEqual(a.state, "INCONCLUSIVE")
        self.assertTrue(a.unresolved_contradiction)

    def test_no_evidence_remains_proposed(self):
        self.assertEqual(assess_hypothesis_evolution("r1", self.registry, self.binding).assessments[0].state, "PROPOSED")

    def test_stale_statement_binding_excludes_evidence(self):
        r = add_hypothesis_evidence(self.registry, evidence_id="e1",
            hypothesis_id="h1", polarity="SUPPORTS", evidence_kind="formal",
            evidence_sha256=E1, description="Evidence.")
        a = assess_hypothesis_evolution("r1", r, {"RH-v1": (2, E2, S)}).assessments[0]
        self.assertEqual(a.state, "INCONCLUSIVE")
        self.assertEqual(a.stale_evidence_ids, ("e1",))

    def test_preserves_superseded_hypothesis(self):
        r = add_hypothesis(self.registry, hypothesis_id="h2", problem_id="riemann",
            statement_id="RH-v1", statement_version=1, statement_sha256=H,
            source_sha256=S, candidate_id="candidate-1", text="Revised lemma.",
            parent_hypothesis_ids=("h1",), supersedes_hypothesis_id="h1")
        states = {x.hypothesis_id: x.state for x in assess_hypothesis_evolution("r1", r, self.binding).assessments}
        self.assertEqual(states["h1"], "SUPERSEDED")
        self.assertEqual(states["h2"], "PROPOSED")

    def test_rejects_unknown_parent(self):
        with self.assertRaises(ValueError):
            add_hypothesis(self.registry, hypothesis_id="h2", problem_id="riemann",
                statement_id="RH-v1", statement_version=1, statement_sha256=H,
                source_sha256=S, candidate_id="candidate-1", text="Child.",
                parent_hypothesis_ids=("missing",))

    def test_rejects_evidence_for_unknown_hypothesis(self):
        with self.assertRaises(ValueError):
            add_hypothesis_evidence(self.registry, evidence_id="e1",
                hypothesis_id="missing", polarity="SUPPORTS", evidence_kind="formal",
                evidence_sha256=E1, description="No parent.")

    def test_rejects_duplicate_evidence_id(self):
        r = add_hypothesis_evidence(self.registry, evidence_id="e1",
            hypothesis_id="h1", polarity="SUPPORTS", evidence_kind="formal",
            evidence_sha256=E1, description="Evidence.")
        with self.assertRaises(ValueError):
            add_hypothesis_evidence(r, evidence_id="e1", hypothesis_id="h1",
                polarity="SUPPORTS", evidence_kind="formal",
                evidence_sha256=E2, description="Duplicate.")

    def test_report_integrity_and_proof_invariants(self):
        report = assess_hypothesis_evolution("r1", self.registry, self.binding)
        validate_hypothesis_evolution_report(report)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertFalse(report.claim_state_mutated)
        with self.assertRaises(ValueError):
            validate_hypothesis_evolution_report(replace(report, theorem_resolution="PROVEN"))


if __name__ == "__main__":
    unittest.main()
