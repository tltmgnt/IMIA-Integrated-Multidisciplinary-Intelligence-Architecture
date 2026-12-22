import unittest
from dataclasses import replace

from imia.millennium_adapters import (
    OPEN, SOLVED, create_research_spec, get_problem_adapter,
    list_problem_adapters, validate_research_spec,
)


class MillenniumAdapterTests(unittest.TestCase):
    def test_registry_contains_all_seven_prize_problems(self):
        self.assertEqual(len(list_problem_adapters()), 7)
        self.assertEqual(len(list_problem_adapters(include_solved=False)), 6)

    def test_six_problems_are_open_and_poincare_is_solved(self):
        open_items = list_problem_adapters(include_solved=False)
        self.assertTrue(all(item.status == OPEN for item in open_items))
        self.assertEqual(get_problem_adapter("poincare-conjecture").status, SOLVED)

    def test_unknown_problem_rejected(self):
        with self.assertRaises(ValueError):
            get_problem_adapter("not-a-millennium-problem")

    def test_each_adapter_has_problem_specific_tracks_and_evidence(self):
        for item in list_problem_adapters():
            self.assertTrue(item.research_tracks)
            self.assertTrue(item.required_evidence)
            self.assertTrue(item.known_boundary)

    def test_open_problem_spec_is_not_verified(self):
        spec = create_research_spec(
            "riemann-hypothesis", spec_id="rh-study-1",
            research_question="Investigate a zero-free region.",
            conjecture_or_target="A precisely scoped intermediate lemma.",
        )
        self.assertEqual(spec.problem_status, OPEN)
        self.assertEqual(spec.proof_validity, "NOT_VERIFIED")
        self.assertFalse(spec.claim_state_mutated)
        validate_research_spec(spec)

    def test_poincare_is_only_historical_or_validation_research(self):
        with self.assertRaises(ValueError):
            create_research_spec(
                "poincare-conjecture", spec_id="p-1",
                research_question="Solve the Poincare conjecture.",
                conjecture_or_target="A new proof.",
            )
        spec = create_research_spec(
            "poincare-conjecture", spec_id="p-2",
            research_question="formalization-benchmark of the historical proof",
            conjecture_or_target="Coverage of a formalized proof artifact.",
        )
        self.assertEqual(spec.problem_status, SOLVED)
        validate_research_spec(spec)

    def test_status_tampering_detected(self):
        spec = create_research_spec(
            "p-vs-np", spec_id="pnp-1",
            research_question="Study circuit lower bounds.",
            conjecture_or_target="A scoped lower-bound lemma.",
        )
        with self.assertRaises(ValueError):
            validate_research_spec(replace(spec, problem_status=SOLVED))

    def test_proof_promotion_rejected(self):
        spec = create_research_spec(
            "hodge-conjecture", spec_id="hodge-1",
            research_question="Study a known class of varieties.",
            conjecture_or_target="A scoped cycle-class statement.",
        )
        with self.assertRaises(ValueError):
            validate_research_spec(replace(spec, proof_validity="PROVED"))

    def test_digest_tampering_detected(self):
        spec = create_research_spec(
            "birch-swinnerton-dyer", spec_id="bsd-1",
            research_question="Compare analytic and algebraic rank in a family.",
            conjecture_or_target="A bounded family-level proposition.",
        )
        with self.assertRaises(ValueError):
            validate_research_spec(replace(spec, spec_sha256="0" * 64))

    def test_empty_research_fields_rejected(self):
        with self.assertRaises(ValueError):
            create_research_spec(
                "navier-stokes", spec_id="ns-1", research_question=" ",
                conjecture_or_target="A scoped regularity criterion.",
            )


if __name__ == "__main__":
    unittest.main()
