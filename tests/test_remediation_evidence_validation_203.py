"""Synthetic tests for artifact-backed remediation validation (Milestone 203)."""
import hashlib
import unittest

from imia.dual_pathway_block_unblock_201 import (
    RemediationEvidence, evaluate_block_gate,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.persistent_blocker_registry_202 import PersistentBlockerRegistry
from imia.remediation_evidence_validation_203 import (
    validate_remediation_artifacts, validate_six_problem_remediation_portfolio,
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make_evidence(problem, gate, eid, org, data):
    criteria = {
        "B1_STATEMENT":"STATEMENT_V1", "B2_FORMALIZATION":"FORMALIZATION_V1",
        "B3_ARTIFACTS":"ARTIFACT_INTEGRITY_V1", "B4_KERNEL":"KERNEL_EXECUTION_V1",
        "B5_REPRODUCTION":"INDEPENDENT_REPRODUCTION_V1", "B6_REVIEW":"EXTERNAL_REVIEW_V1",
        "B7_MATHEMATICS":"MATHEMATICAL_CORRECTNESS_V1", "B8_CERTIFICATION":"EXTERNAL_CERTIFICATION_V1",
    }[gate]
    return RemediationEvidence(eid, problem, gate, criteria, sha(data),
        "issuer-"+org, org, "nonce-"+eid, "2026-12-22T00:00:00Z", "signature")


class ArtifactValidationTests(unittest.TestCase):
    def setUp(self):
        self.problem = OPEN_PROBLEM_IDS[0]
        self.assessment = evaluate_block_gate(self.problem, {})
        self.registry = PersistentBlockerRegistry()
        self.registry.open_assessment(self.assessment, event_prefix="open")
        self.data_a, self.data_b = b"reviewed artifact A", b"reviewed artifact B"
        self.a = make_evidence(self.problem,"B1_STATEMENT","e-a","org-a",self.data_a)
        self.b = make_evidence(self.problem,"B1_STATEMENT","e-b","org-b",self.data_b)
        self.registry.record_evidence(self.a,event_id="store-a")
        self.registry.record_evidence(self.b,event_id="store-b")
        self.verifier = lambda issuer, payload, signature: signature == "signature"

    def test_valid_two_org_evidence_accepted(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry,
            trusted_signature_verifier=self.verifier)
        self.assertIn("B1_STATEMENT",result.upstream_assessment.resolved_gate_ids)

    def test_missing_artifact_rejected(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a},self.registry,trusted_signature_verifier=self.verifier)
        self.assertIn("ARTIFACT_BYTES_MISSING_OR_NOT_BYTES",
            result.artifact_validations[1].blockers)

    def test_empty_artifact_rejected(self):
        empty=make_evidence(self.problem,"B1_STATEMENT","empty","org-c",b"")
        self.registry.record_evidence(empty,event_id="store-empty")
        result=validate_remediation_artifacts(self.assessment,(empty,),{"empty":b""},
            self.registry,trusted_signature_verifier=self.verifier)
        self.assertIn("ARTIFACT_BYTES_EMPTY",result.artifact_validations[0].blockers)

    def test_digest_mismatch_rejected(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":b"tampered","e-b":self.data_b},self.registry,
            trusted_signature_verifier=self.verifier)
        self.assertIn("ARTIFACT_DIGEST_MISMATCH",result.artifact_validations[0].blockers)

    def test_non_bytes_rejected(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,),
            {"e-a":"not bytes"},self.registry,trusted_signature_verifier=self.verifier)
        self.assertIn("ARTIFACT_BYTES_MISSING_OR_NOT_BYTES",result.artifact_validations[0].blockers)

    def test_unrecorded_evidence_rejected(self):
        new=make_evidence(self.problem,"B1_STATEMENT","unrecorded","org-z",b"z")
        result=validate_remediation_artifacts(self.assessment,(new,),
            {"unrecorded":b"z"},self.registry,trusted_signature_verifier=self.verifier)
        self.assertIn("EVIDENCE_NOT_EXACTLY_RECORDED_IN_REGISTRY",
            result.artifact_validations[0].blockers)

    def test_exact_registry_payload_required(self):
        changed=RemediationEvidence(self.a.evidence_id,self.a.problem_id,self.a.gate_id,
            self.a.acceptance_criteria_id,self.a.artifact_sha256,self.a.issuer_id,
            self.a.organization_id,self.a.nonce,self.a.issued_at_utc,"different-signature")
        result=validate_remediation_artifacts(self.assessment,(changed,),
            {"e-a":self.data_a},self.registry,trusted_signature_verifier=self.verifier)
        self.assertIn("EVIDENCE_NOT_EXACTLY_RECORDED_IN_REGISTRY",
            result.artifact_validations[0].blockers)

    def test_missing_verifier_stays_blocked(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry)
        self.assertEqual(result.upstream_assessment.decision,"BLOCKED_REMEDIATION_IN_PROGRESS")

    def test_bad_signature_stays_blocked(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry,
            trusted_signature_verifier=lambda *args:False)
        self.assertEqual(result.accepted_evidence_ids,())

    def test_same_org_does_not_meet_diversity(self):
        b=make_evidence(self.problem,"B1_STATEMENT","e-c","org-a",self.data_b)
        self.registry.record_evidence(b,event_id="store-c")
        result=validate_remediation_artifacts(self.assessment,(self.a,b),
            {"e-a":self.data_a,"e-c":self.data_b},self.registry,
            trusted_signature_verifier=self.verifier)
        self.assertEqual(result.upstream_assessment.decision,"BLOCKED_REMEDIATION_IN_PROGRESS")

    def test_wrong_problem_rejected(self):
        other=make_evidence(OPEN_PROBLEM_IDS[1],"B1_STATEMENT","other","org-a",self.data_a)
        with self.assertRaises(ValueError):
            validate_remediation_artifacts(self.assessment,(other,),{"other":self.data_a},self.registry)

    def test_duplicate_evidence_rejected(self):
        with self.assertRaises(ValueError):
            validate_remediation_artifacts(self.assessment,(self.a,self.a),
                {"e-a":self.data_a},self.registry)

    def test_missing_registry_rejected(self):
        with self.assertRaises(ValueError):
            validate_remediation_artifacts(self.assessment,(self.a,),{"e-a":self.data_a},None)

    def test_invalid_registry_chain_rejected(self):
        self.registry._events[0] = object()
        with self.assertRaises(ValueError):
            validate_remediation_artifacts(self.assessment,(self.a,),{"e-a":self.data_a},self.registry)

    def test_unrelated_gate_evidence_does_not_clear_gate(self):
        other=make_evidence(self.problem,"B2_FORMALIZATION","other-gate","org-c",self.data_a)
        self.registry.record_evidence(other,event_id="store-other")
        result=validate_remediation_artifacts(self.assessment,(other,),{"other-gate":self.data_a},
            self.registry,trusted_signature_verifier=self.verifier)
        self.assertNotIn("B1_STATEMENT",result.upstream_assessment.resolved_gate_ids)

    def test_missing_second_org_stays_blocked(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,),
            {"e-a":self.data_a},self.registry,trusted_signature_verifier=self.verifier)
        self.assertEqual(result.upstream_assessment.decision,"BLOCKED_REMEDIATION_IN_PROGRESS")

    def test_validated_gate_not_proof_acceptance(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry,
            trusted_signature_verifier=self.verifier)
        self.assertEqual(result.proof_validity,"NOT_VERIFIED")
        self.assertEqual(result.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(result.claim_state_mutated)

    def test_report_digest_is_deterministic(self):
        args=(self.assessment,(self.a,self.b),{"e-a":self.data_a,"e-b":self.data_b},self.registry)
        x=validate_remediation_artifacts(*args,trusted_signature_verifier=self.verifier)
        y=validate_remediation_artifacts(*args,trusted_signature_verifier=self.verifier)
        self.assertEqual(x.report_sha256,y.report_sha256)

    def test_six_problem_missing_registries_blocked(self):
        assessments=tuple(evaluate_block_gate(pid,{}) for pid in OPEN_PROBLEM_IDS)
        report=validate_six_problem_remediation_portfolio(assessments,{}, {}, {})
        self.assertEqual(report["blocked_problem_count"],6)

    def test_six_problem_canonical_order_required(self):
        assessments=tuple(evaluate_block_gate(pid,{}) for pid in reversed(OPEN_PROBLEM_IDS))
        with self.assertRaises(ValueError):
            validate_six_problem_remediation_portfolio(assessments,{}, {}, {})

    def test_six_problem_unknown_registry_rejected(self):
        assessments=tuple(evaluate_block_gate(pid,{}) for pid in OPEN_PROBLEM_IDS)
        with self.assertRaises(ValueError):
            validate_six_problem_remediation_portfolio(assessments,{}, {}, {"poincare":self.registry})

    def test_artifact_id_path_traversal_rejected(self):
        bad=make_evidence(self.problem,"B1_STATEMENT","../escape","org-a",b"x")
        self.registry.record_evidence(bad,event_id="store-bad")
        with self.assertRaises(ValueError):
            validate_remediation_artifacts(self.assessment,(bad,),{"../escape":b"x"},
                self.registry,trusted_signature_verifier=self.verifier)

    def test_all_valid_bytes_are_recomputed(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry,
            trusted_signature_verifier=self.verifier)
        self.assertEqual(result.artifact_validations[0].computed_sha256,sha(self.data_a))

    def test_resolution_events_only_after_verified_reassessment(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry,
            trusted_signature_verifier=self.verifier)
        self.assertEqual(result.upstream_assessment.resolved_gate_ids,("B1_STATEMENT",))
        self.assertTrue(any(e.event_type=="BLOCKER_RESOLVED" for e in self.registry.events))

    def test_submission_does_not_count_without_actual_bytes(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {},self.registry,trusted_signature_verifier=self.verifier)
        self.assertEqual(result.accepted_evidence_ids,())

    def test_untrusted_signature_exception_fails_closed(self):
        result=validate_remediation_artifacts(self.assessment,(self.a,self.b),
            {"e-a":self.data_a,"e-b":self.data_b},self.registry,
            trusted_signature_verifier=lambda *args: (_ for _ in ()).throw(RuntimeError("no")))
        self.assertEqual(result.accepted_evidence_ids,())


if __name__ == "__main__":
    unittest.main()
