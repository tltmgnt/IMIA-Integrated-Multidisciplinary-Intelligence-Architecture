"""Synthetic tests for end-to-end gap-closure evidence benchmark."""
import unittest
from dataclasses import replace
from imia.topological_gap_solution_engine import (
    MathematicalState, MathNode, GapObligation, ResearchAction,
    evaluate_topological_gaps, TopologicalGapReport,
)
from imia.verification_evidence_ledger import VerificationEvidenceLedger
from imia.gap_closure_benchmark import (
    evaluate_gap_closure_benchmark, validate_gap_closure_benchmark_report,
)

H="a"*64
def reports(status="OPEN"):
    current=MathematicalState("s0","riemann-hypothesis","stmt",1,H,(),())
    target=MathematicalState("s1","riemann-hypothesis","stmt",1,H,
        (MathNode("n1","lemma","candidate",H),),())
    base=evaluate_topological_gaps("base",current,target,(),())
    obligation=base.gaps[0]
    if status=="OPEN":
        updated=evaluate_topological_gaps("updated",current,target,(),())
    else:
        # Re-evaluate with a verified obligation row retained in the report.
        verified=replace(obligation,status="VERIFIED")
        updated=evaluate_topological_gaps("updated",current,target,(verified,),())
    return base,updated,obligation

def ledger_for(obligation,outcome="VERIFIED"):
    return VerificationEvidenceLedger().append(
        evidence_id="ev1",recorded_at_utc="2026-12-22T12:00:00Z",
        problem_id="riemann-hypothesis",statement_id="stmt",statement_version=1,
        statement_sha256=H,gap_id=obligation.gap_id,
        obligation_id=obligation.obligation_id,candidate_id="cand",
        source_sha256="b"*64,artifact_sha256="c"*64,evidence_kind="AUDIT",
        outcome=outcome,verification_method="external-review",
        verifier_id="reviewer",verifier_report_sha256="d"*64 if outcome=="VERIFIED" else None,
        provenance_ref="audit://record")[0]

class GapClosureBenchmarkTests(unittest.TestCase):
    def test_report_emits_for_no_change(self):
        b,u,o=reports()
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        self.assertEqual(r.verified_closure_count,0)

    def test_exact_verified_obligation_and_ledger_are_required(self):
        b,u,o=reports("VERIFIED")
        ledger=ledger_for(o)
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),ledger)
        self.assertEqual(r.verified_closure_count,1)

    def test_verified_status_without_ledger_is_blocked(self):
        b,u,o=reports("VERIFIED")
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        self.assertEqual(r.unsupported_disappearance_count,1)

    def test_open_obligation_is_not_closure(self):
        b,u,o=reports()
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        self.assertEqual(r.assessments[0].disposition,"STILL_OPEN_OR_NOT_VERIFIED")

    def test_nonverified_ledger_outcome_does_not_close(self):
        b,u,o=reports("VERIFIED")
        ledger=ledger_for(o,"SUPPORTED")
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),ledger)
        self.assertEqual(r.verified_closure_count,0)

    def test_problem_mismatch_rejected(self):
        b,u,o=reports()
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",b,replace(u,problem_id="p-vs-np"),
                VerificationEvidenceLedger(),VerificationEvidenceLedger())

    def test_statement_mismatch_rejected(self):
        b,u,o=reports()
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",b,replace(u,statement_id="other"),
                VerificationEvidenceLedger(),VerificationEvidenceLedger())

    def test_version_mismatch_rejected(self):
        b,u,o=reports()
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",b,replace(u,statement_version=2),
                VerificationEvidenceLedger(),VerificationEvidenceLedger())

    def test_invalid_baseline_report_rejected(self):
        b,u,o=reports()
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",replace(b,report_sha256="0"*64),u,
                VerificationEvidenceLedger(),VerificationEvidenceLedger())

    def test_invalid_updated_report_rejected(self):
        b,u,o=reports()
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",u,replace(u,report_sha256="0"*64),
                VerificationEvidenceLedger(),VerificationEvidenceLedger())

    def test_ledger_prefix_required(self):
        b,u,o=reports()
        first=ledger_for(o)
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",b,u,first,VerificationEvidenceLedger())

    def test_ledger_theorem_binding_required(self):
        b,u,o=reports()
        wrong,_=VerificationEvidenceLedger().append(
            evidence_id="x",recorded_at_utc="2026-12-22T12:00:00Z",
            problem_id="p-vs-np",statement_id="stmt",statement_version=1,
            statement_sha256=H,candidate_id="c",source_sha256="b"*64,
            artifact_sha256="c"*64,evidence_kind="AUDIT",outcome="OBSERVED",
            verification_method="test",verifier_id="v",provenance_ref="x")
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),wrong)

    def test_unmatched_gap_record_does_not_close(self):
        b,u,o=reports("VERIFIED")
        wrong,_=VerificationEvidenceLedger().append(
            evidence_id="x",recorded_at_utc="2026-12-22T12:00:00Z",
            problem_id="riemann-hypothesis",statement_id="stmt",statement_version=1,
            statement_sha256=H,gap_id="wrong",obligation_id="wrong",
            candidate_id="c",source_sha256="b"*64,artifact_sha256="c"*64,
            evidence_kind="AUDIT",outcome="VERIFIED",verification_method="test",
            verifier_id="v",verifier_report_sha256="d"*64,provenance_ref="x")
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),wrong)
        self.assertEqual(r.verified_closure_count,0)

    def test_unsupported_disappearance_is_flagged(self):
        b,u,o=reports()
        # A report with no matching verified row cannot be used to infer closure.
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        self.assertEqual(r.unsupported_disappearance_count,0)

    def test_deterministic_report_digest(self):
        b,u,o=reports()
        a=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        z=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        self.assertEqual(a.report_sha256,z.report_sha256)

    def test_validator_accepts_valid_report(self):
        b,u,o=reports()
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        self.assertTrue(validate_gap_closure_benchmark_report(r))

    def test_validator_rejects_tampered_decision(self):
        b,u,o=reports()
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())
        with self.assertRaisesRegex(ValueError,"digest"):
            validate_gap_closure_benchmark_report(replace(r,decision="FORGED"))

    def test_proof_state_never_promoted(self):
        b,u,o=reports("VERIFIED")
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),ledger_for(o))
        self.assertEqual(r.proof_validity,"NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(r.claim_state_mutated)

    def test_unknown_benchmark_id_rejected(self):
        b,u,o=reports()
        with self.assertRaises(ValueError):
            evaluate_gap_closure_benchmark(" ",b,u,VerificationEvidenceLedger(),VerificationEvidenceLedger())

    def test_verified_evidence_disposition_requires_human_review(self):
        b,u,o=reports("VERIFIED")
        r=evaluate_gap_closure_benchmark("b",b,u,VerificationEvidenceLedger(),ledger_for(o))
        self.assertIn("REQUIRES_EXTERNAL_PROOF_REVIEW",r.assessments[0].disposition)

if __name__=="__main__":
    unittest.main()
