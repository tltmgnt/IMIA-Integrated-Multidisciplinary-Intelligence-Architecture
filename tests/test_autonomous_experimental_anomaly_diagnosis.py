import unittest
from imia.autonomous_experimental_anomaly_diagnosis import (
    Cause, ExperimentalAnomalyRegistry, ReplicationEvidence
)

def ev(identifier="src", **kw):
    values=dict(outcome="positive",protocol_digest="p1",laboratory_id="lab",
                instrument_id="inst",calibration_ref="cal1",provenance_ref="prov1",
                uncertainty_summary="u=0.1")
    values.update(kw)
    return ReplicationEvidence(identifier,**values)

class AnomalyDiagnosisTests(unittest.TestCase):
    def test_no_flags_is_unexplained(self):
        r=ExperimentalAnomalyRegistry().diagnose("d1",ev(),ev("rep"))
        self.assertEqual(r.hypotheses[0].cause,Cause.UNEXPLAINED)
    def test_uncertainty_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",uncertainty_summary="u=0.4"))
        self.assertIn(Cause.MEASUREMENT_UNCERTAINTY,[h.cause for h in r.hypotheses])
    def test_calibration_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",calibration_ref="cal2"))
        self.assertIn(Cause.CALIBRATION_CONCERN,[h.cause for h in r.hypotheses])
    def test_protocol_digest_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",protocol_digest="p2"))
        self.assertIn(Cause.PROTOCOL_DEVIATION,[h.cause for h in r.hypotheses])
    def test_declared_protocol_deviation(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",protocol_deviations=("temperature varied",)))
        self.assertIn(Cause.PROTOCOL_DEVIATION,[h.cause for h in r.hypotheses])
    def test_provenance_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",provenance_ref="prov2"))
        self.assertIn(Cause.PROVENANCE_GAP,[h.cause for h in r.hypotheses])
    def test_environment_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",environmental_differences=("humidity",)))
        self.assertIn(Cause.ENVIRONMENTAL_DIFFERENCE,[h.cause for h in r.hypotheses])
    def test_sample_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",sample_differences=("batch",)))
        self.assertIn(Cause.SAMPLE_OR_POPULATION_DIFFERENCE,[h.cause for h in r.hypotheses])
    def test_analysis_difference(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",analysis_differences=("version",)))
        self.assertIn(Cause.ANALYSIS_PIPELINE_DIFFERENCE,[h.cause for h in r.hypotheses])
    def test_multiple_hypotheses_preserved(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",protocol_digest="p2",
            calibration_ref="cal2",environmental_differences=("humidity",)))
        self.assertGreaterEqual(len(r.hypotheses),3)
    def test_hypotheses_unverified(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",calibration_ref="cal2"))
        self.assertTrue(all(h.status=="UNVERIFIED_HYPOTHESIS" for h in r.hypotheses))
    def test_outcome_discrepancy_recorded(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep",outcome="negative"))
        self.assertIn("Outcome differs",r.observed_discrepancy)
    def test_same_outcome_does_not_claim_discrepancy(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep"))
        self.assertIn("No outcome discrepancy",r.observed_discrepancy)
    def test_same_record_rejected(self):
        with self.assertRaises(ValueError):
            ExperimentalAnomalyRegistry().diagnose("d",ev(),ev())
    def test_duplicate_report_rejected(self):
        reg=ExperimentalAnomalyRegistry()
        reg.diagnose("d",ev(),ev("rep"))
        with self.assertRaises(ValueError):
            reg.diagnose("d",ev(),ev("rep"))
    def test_required_fields(self):
        with self.assertRaises(ValueError):
            ev("bad",provenance_ref="")
    def test_review_required(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep"))
        self.assertEqual(r.disposition,"HUMAN_REVIEW_REQUIRED")
    def test_recommended_checks_present(self):
        r=ExperimentalAnomalyRegistry().diagnose("d",ev(),ev("rep"))
        self.assertGreaterEqual(len(r.recommended_checks),4)
    def test_no_automatic_claim_promotion(self):
        reg=ExperimentalAnomalyRegistry()
        reg.diagnose("d",ev(),ev("rep"))
        self.assertFalse(any("PROMOT" in str(e) for e in reg.audit_events()))
    def test_audit_chain(self):
        reg=ExperimentalAnomalyRegistry()
        reg.diagnose("d",ev(),ev("rep"))
        self.assertTrue(reg.verify_audit_chain())

if __name__=="__main__":
    unittest.main()
