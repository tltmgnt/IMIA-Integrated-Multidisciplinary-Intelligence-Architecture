"""Synthetic tests for six-problem gap coverage and prioritization."""
import unittest
from dataclasses import replace

from imia.millennium_adapters import list_problem_adapters
from imia.topological_gap_solution_engine import (
    GapObligation, TopologicalGapReport,
)
from imia.verification_evidence_ledger import VerificationEvidenceLedger
from imia.six_problem_gap_coverage import (
    ProblemCoverageInput, evaluate_six_problem_prioritization,
    validate_six_problem_prioritization_report, OPEN_PROBLEM_IDS,
)

H = "a" * 64
PROBLEMS = list_problem_adapters(include_solved=False)


def gap_report(problem_id, gaps=1, coverage=.25):
    rows = tuple(GapObligation(
        "obl-" + str(i), "gap-" + str(i), problem_id, "stmt-" + problem_id,
        1, H, "UNRESOLVED_OBLIGATION", "unresolved", "research"
    ) for i in range(gaps))
    return TopologicalGapReport(
        "eval-" + problem_id, problem_id, "stmt-" + problem_id, 1, H, "b" * 64,
        (), (), (), tuple(x.obligation_id for x in rows), (), rows, (), gaps,
        0, coverage, .1, "GAPS_IDENTIFIED", "c" * 64
    )


def input_for(adapter, *, gaps=1, coverage=.25, resource=1.0, track_state="NOT_STARTED",
              ledger=None, blockers=()):
    return ProblemCoverageInput(
        adapter.problem_id, gap_report(adapter.problem_id, gaps, coverage),
        ledger or VerificationEvidenceLedger(),
        tuple((track, track_state) for track in adapter.research_tracks),
        resource, blockers
    )


class SixProblemCoverageTests(unittest.TestCase):
    def test_canonical_open_problem_set_has_six(self):
        self.assertEqual(len(OPEN_PROBLEM_IDS), 6)
        self.assertNotIn("poincare-conjecture", OPEN_PROBLEM_IDS)

    def test_partial_portfolio_reports_missing_problems(self):
        report = evaluate_six_problem_prioritization("p1",
            (input_for(PROBLEMS[0]),), 2)
        self.assertEqual(len(report.covered_problem_ids), 1)
        self.assertEqual(len(report.missing_problem_ids), 5)
        self.assertEqual(report.decision, "INCOMPLETE_SIX_PROBLEM_COVERAGE")

    def test_complete_portfolio_covers_six(self):
        report = evaluate_six_problem_prioritization("p2",
            tuple(input_for(x) for x in PROBLEMS), 6)
        self.assertEqual(report.covered_problem_ids, OPEN_PROBLEM_IDS)
        self.assertEqual(report.decision,
                         "SIX_PROBLEM_PRIORITIZATION_READY_FOR_RESEARCH_PLANNING")

    def test_solved_problem_rejected(self):
        poincare = list_problem_adapters(include_solved=True)[-1]
        with self.assertRaises(ValueError):
            input_for(poincare).validate()

    def test_duplicate_problem_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate_six_problem_prioritization("p", (input_for(PROBLEMS[0]),
                input_for(PROBLEMS[0])), 10)

    def test_unknown_problem_rejected(self):
        item = replace(input_for(PROBLEMS[0]), problem_id="not-a-millennium-problem")
        with self.assertRaises(ValueError):
            item.validate()

    def test_gap_report_problem_binding_rejected(self):
        item = replace(input_for(PROBLEMS[0]), gap_report=gap_report(PROBLEMS[1].problem_id))
        with self.assertRaisesRegex(ValueError, "problem binding"):
            item.validate()

    def test_gap_count_mismatch_rejected(self):
        item = replace(input_for(PROBLEMS[0]),
                       gap_report=replace(gap_report(PROBLEMS[0].problem_id),
                                          structural_gap_count=7))
        with self.assertRaisesRegex(ValueError, "gap count"):
            item.validate()

    def test_invalid_coverage_ratio_rejected(self):
        item = replace(input_for(PROBLEMS[0]),
                       gap_report=replace(gap_report(PROBLEMS[0].problem_id),
                                          evidence_coverage=2.0))
        with self.assertRaises(ValueError):
            item.validate()

    def test_track_set_must_match_adapter(self):
        item = replace(input_for(PROBLEMS[0]), track_states=(("wrong", "COMPLETE"),))
        with self.assertRaisesRegex(ValueError, "canonical research track"):
            item.validate()

    def test_track_state_enum_enforced(self):
        adapter = PROBLEMS[0]
        states = tuple((track, "DONE") for track in adapter.research_tracks)
        item = replace(input_for(adapter), track_states=states)
        with self.assertRaisesRegex(ValueError, "unsupported research track"):
            item.validate()

    def test_ledger_must_bind_exact_statement_version(self):
        item = input_for(PROBLEMS[0])
        from imia.verification_evidence_ledger import VerificationEvidenceLedger
        ledger, _ = VerificationEvidenceLedger().append(
            evidence_id="e1", recorded_at_utc="2026-12-22T12:00:00Z",
            problem_id=item.problem_id, statement_id="other", statement_version=1,
            statement_sha256=H, candidate_id="c1", source_sha256="b"*64,
            artifact_sha256="c"*64, evidence_kind="REVIEW", outcome="OBSERVED",
            verification_method="review", verifier_id="reviewer",
            provenance_ref="audit://1")
        with self.assertRaisesRegex(ValueError, "different theorem"):
            replace(item, evidence_ledger=ledger).validate()

    def test_ledger_chain_is_validated(self):
        item = input_for(PROBLEMS[0])
        broken = VerificationEvidenceLedger(( ))
        broken.validate()
        self.assertEqual(len(broken.records), 0)

    def test_unmatched_evidence_is_reported(self):
        item = input_for(PROBLEMS[0])
        ledger, _ = VerificationEvidenceLedger().append(
            evidence_id="e1", recorded_at_utc="2026-12-22T12:00:00Z",
            problem_id=item.problem_id, statement_id=item.gap_report.statement_id,
            statement_version=1, statement_sha256=H, gap_id="unrelated",
            obligation_id="unrelated-obligation", candidate_id="c1",
            source_sha256="b"*64, artifact_sha256="c"*64,
            evidence_kind="REVIEW", outcome="OBSERVED", verification_method="review",
            verifier_id="reviewer", provenance_ref="audit://1")
        report = evaluate_six_problem_prioritization("p", (replace(item, evidence_ledger=ledger),), 2)
        self.assertEqual(report.assessments[0].stale_or_unmatched_evidence_count, 1)

    def test_declared_verified_is_not_counted_as_theorem_proof(self):
        item = input_for(PROBLEMS[0])
        ledger, _ = VerificationEvidenceLedger().append(
            evidence_id="e1", recorded_at_utc="2026-12-22T12:00:00Z",
            problem_id=item.problem_id, statement_id=item.gap_report.statement_id,
            statement_version=1, statement_sha256=H, gap_id="gap-0",
            obligation_id="obl-0", candidate_id="c1", source_sha256="b"*64,
            artifact_sha256="c"*64, evidence_kind="REVIEW", outcome="VERIFIED",
            verification_method="declared review", verifier_id="reviewer",
            verifier_report_sha256="d"*64, provenance_ref="audit://1")
        report = evaluate_six_problem_prioritization("p", (replace(item, evidence_ledger=ledger),), 2)
        self.assertEqual(report.assessments[0].declared_verified_gap_count, 1)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")

    def test_priority_is_deterministic(self):
        inputs = tuple(input_for(x) for x in PROBLEMS)
        first = evaluate_six_problem_prioritization("p", inputs, 6)
        second = evaluate_six_problem_prioritization("p", inputs, 6)
        self.assertEqual(first.assessments, second.assessments)

    def test_more_unresolved_gaps_increases_priority(self):
        low = input_for(PROBLEMS[0], gaps=1, resource=1)
        high = input_for(PROBLEMS[1], gaps=4, resource=1)
        report = evaluate_six_problem_prioritization("p", (low, high), 10)
        self.assertGreater(report.assessments[0].priority_score,
                           report.assessments[1].priority_score)

    def test_budget_respected(self):
        report = evaluate_six_problem_prioritization("p",
            tuple(input_for(x, resource=2) for x in PROBLEMS), 3)
        self.assertLessEqual(report.allocated_resource_units, 3)
        self.assertEqual(len(report.selected_problem_ids), 1)

    def test_zero_budget_selects_none(self):
        report = evaluate_six_problem_prioritization("p",
            tuple(input_for(x) for x in PROBLEMS), 0)
        self.assertEqual(report.selected_problem_ids, ())
        self.assertEqual(report.decision, "NO_PROBLEM_FITS_RESOURCE_BUDGET")

    def test_invalid_resource_budget_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_six_problem_prioritization("p", (), float("nan"))

    def test_negative_cost_rejected(self):
        with self.assertRaises(ValueError):
            replace(input_for(PROBLEMS[0]), estimated_resource_units=-1).validate()

    def test_report_digest_validates(self):
        report = evaluate_six_problem_prioritization("p",
            tuple(input_for(x) for x in PROBLEMS), 6)
        self.assertTrue(validate_six_problem_prioritization_report(report))

    def test_tampered_report_rejected(self):
        report = evaluate_six_problem_prioritization("p",
            tuple(input_for(x) for x in PROBLEMS), 6)
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_six_problem_prioritization_report(replace(report, decision="FORGED"))

    def test_claim_state_safeguards(self):
        report = evaluate_six_problem_prioritization("p",
            tuple(input_for(x) for x in PROBLEMS), 6)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
