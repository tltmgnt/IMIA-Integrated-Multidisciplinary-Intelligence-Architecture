import unittest
from dataclasses import replace

from imia.prioritization import (
    OPEN_PROBLEM_IDS, ResearchOpportunity, prioritize_research,
    validate_prioritization_report,
)


D = "a" * 64


def opportunity(oid, problem="riemann-hypothesis", cost=2.0, **values):
    defaults = dict(
        structural_gap=0.8, expected_research_value=0.9,
        uncertainty_reduction=0.7, dependency_readiness=0.6,
        evidence_readiness=0.5, execution_feasibility=0.8,
    )
    defaults.update(values)
    return ResearchOpportunity(
        opportunity_id=oid, problem_id=problem, research_track="test-track",
        research_question="Test a well-scoped mathematical subproblem",
        estimated_resource_units=cost, evidence_basis="Synthetic fixture",
        evidence_sha256=D, **defaults,
    )


class PrioritizationTests(unittest.TestCase):
    def test_only_six_open_problem_ids_are_prioritized(self):
        self.assertEqual(len(OPEN_PROBLEM_IDS), 6)
        with self.assertRaisesRegex(ValueError, "only the six open"):
            prioritize_research("plan", [opportunity("p", "poincare-conjecture")], resource_budget_units=2)

    def test_weighted_score_and_resource_efficiency(self):
        report = prioritize_research("plan-1", [opportunity("a")], resource_budget_units=3)
        row = report.scores[0]
        self.assertAlmostEqual(row.weighted_merit, 0.745)
        self.assertAlmostEqual(row.priority_score, 0.3725)
        validate_prioritization_report(report)

    def test_budget_selects_highest_efficiency_first(self):
        report = prioritize_research(
            "plan-2", [opportunity("low", cost=2, structural_gap=0.2),
                      opportunity("high", cost=1, structural_gap=1.0)],
            resource_budget_units=1,
        )
        self.assertEqual(report.selected_opportunity_ids, ("high",))
        self.assertEqual(report.allocated_resource_units, 1.0)

    def test_budget_may_leave_resources_unallocated(self):
        report = prioritize_research("plan-3", [opportunity("large", cost=5)], resource_budget_units=2)
        self.assertEqual(report.selected_opportunity_ids, ())
        self.assertEqual(report.unallocated_resource_units, 2.0)

    def test_ties_are_deterministic(self):
        report = prioritize_research(
            "plan-4", [opportunity("z"), opportunity("a")], resource_budget_units=10
        )
        self.assertEqual([x.opportunity_id for x in report.scores], ["a", "z"])

    def test_invalid_dimension_and_resource_cost_are_rejected(self):
        with self.assertRaisesRegex(ValueError, r"\[0, 1\]"):
            opportunity("bad", structural_gap=1.1).validate()
        with self.assertRaisesRegex(ValueError, "positive"):
            opportunity("bad-cost", cost=0).validate()

    def test_duplicate_opportunity_ids_are_rejected(self):
        item = opportunity("same")
        with self.assertRaisesRegex(ValueError, "unique"):
            prioritize_research("plan-5", [item, item], resource_budget_units=5)

    def test_report_tampering_is_detected(self):
        report = prioritize_research("plan-6", [opportunity("a")], resource_budget_units=3)
        tampered = replace(report, unallocated_resource_units=99)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            validate_prioritization_report(tampered)

    def test_report_tracks_uncovered_open_problems(self):
        report = prioritize_research("plan-7", [opportunity("a")], resource_budget_units=3)
        self.assertEqual(report.uncovered_open_problems, tuple(x for x in OPEN_PROBLEM_IDS if x != "riemann-hypothesis"))
        validate_prioritization_report(report)


if __name__ == "__main__":
    unittest.main()
