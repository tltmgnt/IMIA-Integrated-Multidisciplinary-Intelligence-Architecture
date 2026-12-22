import unittest
from imia.end_to_end_millennium_validation import (
    OPEN_PROBLEM_IDS, STAGES, ValidationBinding, assess_campaign,
    assess_portfolio, create_stage_record, poincare_positive_control_allowed,
    validate_campaign_report, validate_portfolio_report,
)

def make_binding(problem="riemann-hypothesis", candidate="candidate-1"):
    return ValidationBinding("campaign-"+problem,problem,candidate,"statement-v1",1,"a"*64,"b"*64)

def records(bound=None):
    bound=bound or make_binding()
    return tuple(create_stage_record(stage=s,state="COMPLETE",outcome="RECORDED",
        binding=bound,evidence_sha256="c"*64) for s in STAGES)

class EndToEndMillenniumValidationTests(unittest.TestCase):
    def test_six_open_problems(self):
        self.assertEqual(len(OPEN_PROBLEM_IDS),6)
        self.assertEqual(len(set(OPEN_PROBLEM_IDS)),6)

    def test_complete_campaign_ready_for_review_not_proof(self):
        r=assess_campaign(make_binding(),records())
        self.assertEqual(r.decision,"READY_FOR_EXTERNAL_HUMAN_REVIEW")
        self.assertEqual(r.proof_validity,"NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")

    def test_missing_stage_blocks(self):
        r=assess_campaign(make_binding(),records()[:-1])
        self.assertIn(STAGES[-1],r.missing_stages)
        self.assertEqual(r.decision,"INCOMPLETE_OR_BLOCKED")

    def test_duplicate_stage_rejected(self):
        xs=records()
        with self.assertRaises(ValueError): assess_campaign(make_binding(),xs+(xs[0],))

    def test_unknown_stage_rejected(self):
        x=records()[0]
        bad=type(x)(**{**x.__dict__,"stage":"UNKNOWN"})
        with self.assertRaises(ValueError): assess_campaign(make_binding(),(bad,))

    def test_stale_statement_binding_blocks(self):
        xs=list(records())
        b=ValidationBinding("campaign-riemann-hypothesis","riemann-hypothesis","candidate-1","statement-v2",2,"d"*64,"b"*64)
        xs[0]=create_stage_record(stage=STAGES[0],state="COMPLETE",outcome="RECORDED",binding=b,evidence_sha256="c"*64)
        self.assertIn(STAGES[0],assess_campaign(make_binding(),xs).stale_stages)

    def test_stale_source_binding_blocks(self):
        xs=list(records())
        b=ValidationBinding("campaign-riemann-hypothesis","riemann-hypothesis","candidate-1","statement-v1",1,"a"*64,"d"*64)
        xs[0]=create_stage_record(stage=STAGES[0],state="COMPLETE",outcome="RECORDED",binding=b,evidence_sha256="c"*64)
        self.assertIn(STAGES[0],assess_campaign(make_binding(),xs).stale_stages)

    def test_partial_stage_blocks(self):
        xs=list(records())
        xs[1]=create_stage_record(stage=STAGES[1],state="PARTIAL",outcome="RECORDED",binding=make_binding(),evidence_sha256="c"*64)
        self.assertIn(STAGES[1],assess_campaign(make_binding(),xs).incomplete_stages)

    def test_adverse_outcome_blocks(self):
        xs=list(records())
        xs[2]=create_stage_record(stage=STAGES[2],state="COMPLETE",outcome="CONTRADICTED",binding=make_binding(),evidence_sha256="c"*64)
        self.assertIn(STAGES[2],assess_campaign(make_binding(),xs).adverse_stages)

    def test_missing_evidence_digest_blocks(self):
        with self.assertRaises(ValueError):
            create_stage_record(stage=STAGES[0],state="COMPLETE",outcome="RECORDED",binding=make_binding(),evidence_sha256="")

    def test_malformed_digest_rejected(self):
        with self.assertRaises(ValueError):
            create_stage_record(stage=STAGES[0],state="COMPLETE",outcome="RECORDED",binding=make_binding(),evidence_sha256="bad")

    def test_campaign_report_tampering_detected(self):
        r=assess_campaign(make_binding(),records())
        object.__setattr__(r,"decision","THEOREM_PROVED")
        with self.assertRaises(ValueError): validate_campaign_report(r)

    def test_portfolio_missing_problem_blocks(self):
        rs=[assess_campaign(make_binding(p),records(make_binding(p))) for p in OPEN_PROBLEM_IDS[:5]]
        report=assess_portfolio("portfolio",rs)
        self.assertEqual(report.decision,"PORTFOLIO_INCOMPLETE")
        self.assertEqual(len(report.missing_problem_ids),1)

    def test_six_problem_portfolio_validates_workflow_only(self):
        rs=[assess_campaign(make_binding(p),records(make_binding(p))) for p in OPEN_PROBLEM_IDS]
        report=assess_portfolio("portfolio",rs)
        self.assertEqual(report.decision,"SIX_CAMPAIGN_WORKFLOW_VALIDATION_READY")
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        validate_portfolio_report(report)

    def test_poincare_is_positive_control_only(self):
        self.assertTrue(poincare_positive_control_allowed(research_mode="PIPELINE_POSITIVE_CONTROL"))
        with self.assertRaises(ValueError): poincare_positive_control_allowed(research_mode="OPEN_PROBLEM_CAMPAIGN")

if __name__ == "__main__":
    unittest.main()
