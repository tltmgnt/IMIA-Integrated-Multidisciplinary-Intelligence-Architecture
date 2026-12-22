import unittest
from dataclasses import replace
from imia.millennium_adapters import list_problem_adapters
from imia.millennium_discovery_benchmark import (
    OPEN_PROBLEM_IDS, ProblemBenchmarkInput, evaluate_problem_benchmark,
    evaluate_millennium_benchmark, validate_millennium_benchmark_report,
)

SHA="a"*64
def make_input(adapter, *, candidates=4, reproduced=2, reviewed=2, lean=1):
    states=tuple((name,"COMPLETE" if i<2 else "NOT_STARTED") for i,name in enumerate(adapter.research_tracks))
    completed=tuple(name for name,state in states if state=="COMPLETE")
    return ProblemBenchmarkInput(
        campaign_id="campaign-"+adapter.problem_id, problem_id=adapter.problem_id,
        statement_id="statement-"+adapter.problem_id, statement_version=1,
        statement_sha256=SHA, source_sha256="b"*64, completed_tracks=completed,
        track_states=states, candidate_count=candidates, obligation_count=10,
        covered_obligation_count=5, evidence_count=8, supporting_evidence_count=4,
        contradicting_evidence_count=1, inconclusive_evidence_count=1,
        reproduced_candidate_count=reproduced, independently_reviewed_candidate_count=reviewed,
        lean_accepted_count=lean, lean_rejected_count=0, lean_inconclusive_count=0,
        resource_units=20.0, elapsed_seconds=120.0, blockers=(),
        evidence_manifest_sha256="c"*64,
    )

class MillenniumDiscoveryBenchmarkTests(unittest.TestCase):
    def test_all_six_open_problems_produce_complete_benchmark(self):
        adapters=list_problem_adapters(include_solved=False)
        self.assertEqual(tuple(x.problem_id for x in adapters),OPEN_PROBLEM_IDS)
        report=evaluate_millennium_benchmark("six-problem-v1",tuple(make_input(x) for x in adapters))
        self.assertEqual(report.decision,"COMPLETE_SIX_PROBLEM_BENCHMARK")
        self.assertEqual(len(report.results),6)
        self.assertEqual(report.aggregate_candidate_count,24)
        self.assertEqual(report.aggregate_obligation_coverage,0.5)
        validate_millennium_benchmark_report(report)

    def test_partial_portfolio_is_explicitly_incomplete(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        report=evaluate_millennium_benchmark("partial",(make_input(adapter),))
        self.assertEqual(report.decision,"INCOMPLETE_SIX_PROBLEM_BENCHMARK")
        self.assertEqual(len(report.missing_problem_ids),5)

    def test_solved_poincare_is_not_an_open_problem_benchmark(self):
        adapter=next(x for x in list_problem_adapters() if x.problem_id=="poincare-conjecture")
        with self.assertRaises(ValueError): evaluate_problem_benchmark(make_input(adapter))

    def test_duplicate_problem_rejected(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        with self.assertRaises(ValueError):
            evaluate_millennium_benchmark("duplicate",(make_input(adapter),make_input(adapter)))

    def test_obligation_overcoverage_rejected(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(make_input(adapter),covered_obligation_count=11))

    def test_evidence_categories_cannot_exceed_total(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(make_input(adapter),supporting_evidence_count=9))

    def test_reproduction_count_cannot_exceed_candidates(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(make_input(adapter),reproduced_candidate_count=5))

    def test_all_canonical_tracks_must_be_present(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        item=make_input(adapter)
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(item,track_states=item.track_states[:-1]))

    def test_completed_tracks_must_match_track_states(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        item=make_input(adapter)
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(item,completed_tracks=()))

    def test_negative_or_nonfinite_resource_values_rejected(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(make_input(adapter),resource_units=-1))
        with self.assertRaises(ValueError): evaluate_problem_benchmark(replace(make_input(adapter),elapsed_seconds=float("nan")))

    def test_problem_result_digest_tampering_detected(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        report=evaluate_millennium_benchmark("tamper",(make_input(adapter),))
        bad_result=replace(report.results[0],candidate_count=999)
        bad=replace(report,results=(bad_result,))
        with self.assertRaises(ValueError): validate_millennium_benchmark_report(bad)

    def test_report_digest_tampering_detected(self):
        adapter=list_problem_adapters(include_solved=False)[0]
        report=evaluate_millennium_benchmark("tamper",(make_input(adapter),))
        with self.assertRaises(ValueError): validate_millennium_benchmark_report(replace(report,aggregate_candidate_count=999))

    def test_proof_state_is_never_promoted(self):
        adapters=list_problem_adapters(include_solved=False)
        report=evaluate_millennium_benchmark("six-problem-v1",tuple(make_input(x) for x in adapters))
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
        validate_millennium_benchmark_report(report)

if __name__=="__main__": unittest.main()
