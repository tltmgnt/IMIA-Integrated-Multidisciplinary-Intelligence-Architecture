import unittest
from dataclasses import replace

from imia.scientific_gap_intake_216 import (
    DIMENSION_WEIGHTS, calculate_priority, prioritize_gaps, register_gap,
    validate_ranking,
)


def make_gap(gap_id="gap-alpha", **overrides):
    fields = dict(
        gap_id=gap_id, domain_id="life_sciences", discipline_id="genetics",
        title="Unresolved regulatory interaction", 
        gap_statement="The interaction between two registered factors is uncertain.",
        research_question="Under what conditions does factor A alter factor B?",
        significance=4, uncertainty=4, evidence_gap=5, tractability=3,
        feasibility=4, urgency=2, evidence_quality="UNASSESSED",
        evidence_refs=("literature-review:pending",),
        assumptions=("Candidate interaction is measurable.",),
        blockers=(), safeguards=("source_provenance", "domain_expert_review"),
        state="ACCEPTED_FOR_STUDY",
    )
    fields.update(overrides)
    return register_gap(**fields)


class ScientificGapIntakeTests(unittest.TestCase):
    def test_weighted_score_is_bounded(self):
        self.assertEqual(calculate_priority({k: 5 for k in DIMENSION_WEIGHTS}), 100.0)
        self.assertEqual(calculate_priority({k: 0 for k in DIMENSION_WEIGHTS}), 0.0)

    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(DIMENSION_WEIGHTS.values()), 1.0)

    def test_gap_registers_as_eligible_when_accepted_and_unblocked(self):
        gap = make_gap()
        self.assertTrue(gap.eligible_for_scheduling)
        self.assertGreater(gap.priority_score, 0)

    def test_proposed_gap_is_not_schedule_eligible(self):
        gap = make_gap(state="PROPOSED")
        self.assertFalse(gap.eligible_for_scheduling)

    def test_blocker_prevents_scheduling(self):
        gap = make_gap(blockers=("ethics approval pending",))
        self.assertFalse(gap.eligible_for_scheduling)

    def test_unknown_domain_rejected(self):
        with self.assertRaises(ValueError):
            make_gap(domain_id="alchemy")

    def test_wrong_domain_discipline_pair_rejected(self):
        with self.assertRaises(ValueError):
            make_gap(discipline_id="astrophysics")

    def test_out_of_range_score_rejected(self):
        with self.assertRaises(ValueError):
            make_gap(significance=6)

    def test_boolean_score_rejected(self):
        with self.assertRaises(ValueError):
            make_gap(urgency=True)

    def test_missing_research_question_rejected(self):
        with self.assertRaises(ValueError):
            make_gap(research_question=" ")

    def test_digest_detects_tampering(self):
        gap = make_gap()
        with self.assertRaises(ValueError):
            replace(gap, title="tampered").validate()

    def test_priority_reproducible_and_descending(self):
        high = make_gap("gap-high", significance=5, uncertainty=5, evidence_gap=5,
                        tractability=5, feasibility=5, urgency=5)
        low = make_gap("gap-low", significance=1, uncertainty=1, evidence_gap=1,
                       tractability=1, feasibility=1, urgency=1)
        report = prioritize_gaps((low, high))
        self.assertEqual([x["gap_id"] for x in report["ranking"]], ["gap-high", "gap-low"])

    def test_blocked_gap_never_outranks_eligible_gap_for_scheduling(self):
        blocked = make_gap("gap-blocked", blockers=("data permission pending",))
        eligible = make_gap("gap-eligible", significance=1, uncertainty=1, evidence_gap=1,
                            tractability=1, feasibility=1, urgency=1)
        report = prioritize_gaps((blocked, eligible))
        self.assertEqual(report["ranking"][0]["gap_id"], "gap-eligible")

    def test_duplicate_ids_rejected(self):
        gap = make_gap()
        with self.assertRaises(ValueError):
            prioritize_gaps((gap, gap))

    def test_report_preserves_no_execution_claim(self):
        report = prioritize_gaps((make_gap(),))
        self.assertFalse(report["research_executed"])
        self.assertFalse(report["findings_claimed"])
        self.assertEqual(report["proof_validity"], "NOT_VERIFIED")

    def test_report_invariants_validate(self):
        self.assertTrue(validate_ranking(prioritize_gaps((make_gap(),))))

    def test_report_tampering_detected_by_count_invariant(self):
        report = prioritize_gaps((make_gap(),))
        report["eligible_count"] = 99
        with self.assertRaises(ValueError):
            validate_ranking(report)


if __name__ == "__main__":
    unittest.main()
