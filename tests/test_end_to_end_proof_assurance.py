import hashlib, json, unittest
from dataclasses import replace, asdict
from imia.integrated_proof_acceptance import IntegratedAcceptanceAssessment, IntegratedAcceptanceReport
from imia.external_proof_audit import ExternalAuditCaseAssessment, ExternalProofAuditReport
from imia.end_to_end_proof_assurance import (
    ProofAssuranceRegistry, evaluate_proof_assurance_chain,
    append_proof_assurance_report, validate_proof_assurance_report,
    validate_proof_assurance_registry,
)

SHA="a"*64
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str,allow_nan=False).encode()).hexdigest()

def make_chain(*, integrated_decision="ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW",
               audit_decision="EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION",
               claim="claim-1", candidate="candidate-1", case="case-1"):
    provisional=IntegratedAcceptanceAssessment(
        case_id=case, claim_id=claim, candidate_id=candidate,
        decision=integrated_decision, blockers=(), evidence_digests=(
            ("statement_sha256",SHA),("source_sha256","b"*64)),
        supporting_reviewers=("reviewer-a","reviewer-b"), assessment_sha256="")
    assessment=replace(provisional,assessment_sha256=digest(asdict(provisional)))
    ip={"workflow_id":"workflow-1","assessments":[asdict(assessment)],
        "case_count":1,"eligible_count":int(integrated_decision=="ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW"),
        "blocked_count":int(integrated_decision=="BLOCKED"),
        "rejected_count":int(integrated_decision=="REJECTED"),
        "proof_validity":"NOT_VERIFIED","claim_state_mutated":False}
    integrated=IntegratedAcceptanceReport(
        "workflow-1",(assessment,),1,ip["eligible_count"],ip["blocked_count"],
        ip["rejected_count"],digest(ip))
    ea=ExternalAuditCaseAssessment(
        case_id=case,claim_id=claim,candidate_id=candidate,
        decision=audit_decision,audit_id="audit-1",blockers=(),findings=(),
        auditor_organization="external-org",audit_evidence_sha256="c"*64,
        assessment_sha256="")
    ea=replace(ea,assessment_sha256=digest(asdict(ea)))
    ep={"workflow_id":"audit-workflow-1","acceptance_report_sha256":integrated.report_sha256,
        "assessments":[asdict(ea)],"case_count":1,
        "accepted_count":int(audit_decision=="EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION"),
        "blocked_count":int(audit_decision=="BLOCKED"),"rejected_count":int(audit_decision=="REJECTED"),
        "proof_validity":"NOT_VERIFIED","theorem_resolution":"NOT_ASSESSED","claim_state_mutated":False}
    external=ExternalProofAuditReport(
        "audit-workflow-1",integrated.report_sha256,(ea,),1,ep["accepted_count"],
        ep["blocked_count"],ep["rejected_count"],digest(ep))
    return integrated,external

class EndToEndProofAssuranceTests(unittest.TestCase):
    def test_accepted_chain_reaches_final_human_decision_handoff(self):
        i,e=make_chain()
        r=evaluate_proof_assurance_chain(i,e)
        self.assertEqual(r.decision,"ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION")
        self.assertEqual(r.ready_count,1)
        validate_proof_assurance_report(r)

    def test_upstream_blocked_case_remains_blocked(self):
        i,e=make_chain(integrated_decision="BLOCKED",audit_decision="BLOCKED")
        r=evaluate_proof_assurance_chain(i,e)
        self.assertEqual(r.cases[0].final_handoff_decision,"BLOCKED")

    def test_external_rejection_propagates(self):
        i,e=make_chain(audit_decision="REJECTED")
        r=evaluate_proof_assurance_chain(i,e)
        self.assertEqual(r.cases[0].final_handoff_decision,"REJECTED")

    def test_external_blocked_case_does_not_advance(self):
        i,e=make_chain(audit_decision="BLOCKED")
        r=evaluate_proof_assurance_chain(i,e)
        self.assertEqual(r.decision,"PORTFOLIO_REQUIRES_REVIEW")

    def test_external_report_must_bind_exact_acceptance_digest(self):
        i,e=make_chain()
        with self.assertRaises(ValueError):
            evaluate_proof_assurance_chain(i,replace(e,acceptance_report_sha256="d"*64))

    def test_external_report_must_cover_exact_case_set(self):
        i,e=make_chain()
        with self.assertRaises(ValueError):
            evaluate_proof_assurance_chain(i,replace(e,assessments=()))

    def test_claim_candidate_mismatch_rejected(self):
        i,e=make_chain()
        bad=replace(e.assessments[0],candidate_id="other-candidate")
        bad=replace(bad,assessment_sha256=digest({**asdict(bad),"assessment_sha256":""}))
        ep={"workflow_id":e.workflow_id,"acceptance_report_sha256":e.acceptance_report_sha256,
            "assessments":[asdict(bad)],"case_count":1,"accepted_count":1,"blocked_count":0,
            "rejected_count":0,"proof_validity":"NOT_VERIFIED","theorem_resolution":"NOT_ASSESSED",
            "claim_state_mutated":False}
        tampered=replace(e,assessments=(bad,),report_sha256=digest(ep))
        with self.assertRaises(ValueError): evaluate_proof_assurance_chain(i,tampered)

    def test_case_digest_tampering_detected(self):
        i,e=make_chain()
        bad=replace(e.assessments[0],findings=("changed",))
        with self.assertRaises(ValueError): evaluate_proof_assurance_chain(i,replace(e,assessments=(bad,)))

    def test_integrated_report_digest_tampering_detected(self):
        i,e=make_chain()
        with self.assertRaises(ValueError): evaluate_proof_assurance_chain(replace(i,eligible_count=0),e)

    def test_evidence_manifest_includes_both_upstream_reports(self):
        i,e=make_chain()
        r=evaluate_proof_assurance_chain(i,e)
        keys=dict(r.cases[0].evidence_digests)
        self.assertEqual(keys["integrated_acceptance_report_sha256"],i.report_sha256)
        self.assertEqual(keys["external_audit_report_sha256"],e.report_sha256)

    def test_append_only_registry_accepts_new_workflow(self):
        i,e=make_chain()
        r=evaluate_proof_assurance_chain(i,e)
        registry=append_proof_assurance_report(ProofAssuranceRegistry(),r)
        self.assertEqual(len(registry.reports),1)
        validate_proof_assurance_registry(registry)

    def test_duplicate_workflow_cannot_be_appended(self):
        i,e=make_chain()
        r=evaluate_proof_assurance_chain(i,e)
        registry=append_proof_assurance_report(ProofAssuranceRegistry(),r)
        with self.assertRaises(ValueError): append_proof_assurance_report(registry,r)

    def test_report_tampering_detected(self):
        i,e=make_chain()
        r=evaluate_proof_assurance_chain(i,e)
        with self.assertRaises(ValueError): validate_proof_assurance_report(replace(r,ready_count=0))

    def test_proof_state_is_never_promoted(self):
        i,e=make_chain()
        r=evaluate_proof_assurance_chain(i,e)
        self.assertEqual(r.proof_validity,"NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(r.claim_state_mutated)
        with self.assertRaises(ValueError):
            validate_proof_assurance_report(replace(r,proof_validity="VERIFIED"))

if __name__=="__main__": unittest.main()
