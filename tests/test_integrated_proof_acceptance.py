import hashlib
import unittest
from dataclasses import asdict, replace

from imia.proof_integrity_gate import ProofIntegrityAssessment
from imia.lean_kernel_attestation import KernelAttestationPayload, SignedKernelAttestation
from imia.independent_kernel_replay import IndependentReplayRecord
from imia.reproducible_execution_environment import EnvironmentAssessment
from imia.independent_mathematical_review import (
    CaseReviewReproductionAssessment, IndependentReviewReproductionReport,
)
from imia.integrated_proof_acceptance import (
    IntegratedAcceptanceCase, IntegratedAcceptanceRegistry,
    append_integrated_acceptance_report, assess_integrated_proof_acceptance,
    validate_integrated_acceptance_registry,
)


def digest(value):
    import json
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        default=str,
    ).encode("utf-8")).hexdigest()


def sha(char):
    return char * 64


class IntegratedProofAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.case = IntegratedAcceptanceCase(
            case_id="case-rh-1", claim_id="claim-rh-1",
            candidate_id="candidate-rh-1", statement_id="statement-rh-1",
            statement_version=1, statement_sha256=sha("1"), source_sha256=sha("2"),
            certificate_id="certificate-rh-1", benchmark_report_sha256=sha("3"),
            benchmark_result_sha256=sha("4"), review_report_sha256=sha("5"),
            replay_id="replay-rh-1", attestation_id="attestation-rh-1",
            environment_assessment_sha256=sha("6"), allowed_axioms=(),
        )
        self.integrity = ProofIntegrityAssessment(
            certificate_id=self.case.certificate_id, claim_id=self.case.claim_id,
            decision="ELIGIBLE_FOR_FINAL_REVIEW", reasons=(),
            formal_check_id="formal-check-rh-1",
            traceability_review_id="trace-review-rh-1",
            audited_axioms=(), accounted_assumptions=(),
            unresolved_dependencies=(),
        )
        self.payload = KernelAttestationPayload(
            attestation_id=self.case.attestation_id, key_id="key-1",
            runner_id="runner-a", runner_profile="lean-pinned",
            candidate_id=self.case.candidate_id, problem_id="riemann-hypothesis",
            statement_id=self.case.statement_id, statement_version=1,
            statement_sha256=self.case.statement_sha256,
            source_sha256=self.case.source_sha256,
            execution_result_sha256=sha("7"), lean_version="4.12.0",
            kernel_version="Lean 4.12.0", kernel_binary_sha256=sha("8"),
            project_manifest_sha256=sha("9"), kernel_outcome="KERNEL_ACCEPTED",
            kernel_returncode=0, issued_at_utc="2026-12-22T12:00:00Z",
            nonce="nonce-1",
        )
        self.attestation = SignedKernelAttestation(self.payload, sha("a"))
        replay_fields = {
            "replay_id": self.case.replay_id,
            "original_attestation_id": self.case.attestation_id,
            "candidate_id": self.case.candidate_id,
            "statement_id": self.case.statement_id,
            "statement_version": 1, "source_sha256": self.case.source_sha256,
            "original_execution_sha256": sha("7"), "replay_runner_id": "runner-b",
            "environment_id": "env-b", "status": "INDEPENDENT_REPLAY_CONFIRMED",
            "reasons": ["synthetic test replay"],
            "proof_validity": "NOT_VERIFIED", "claim_state_mutated": False,
        }
        self.replay = IndependentReplayRecord(
            **{**replay_fields, "reasons": tuple(replay_fields["reasons"]),
               "result_sha256": digest(replay_fields)}
        )
        env_fields = {
            "assessment_id": "environment-" + sha("b"), "replay_id": self.case.replay_id,
            "manifest_id": "manifest-1", "manifest_sha256": sha("b"),
            "status": "ENVIRONMENT_ATTESTED", "authenticated": True,
            "reasons": ["synthetic signed environment"], "proof_validity": "NOT_VERIFIED",
            "claim_state_mutated": False,
        }
        self.environment = EnvironmentAssessment(
            **{**env_fields, "reasons": tuple(env_fields["reasons"]),
               "assessment_sha256": digest(env_fields)}
        )
        self.case = replace(
            self.case,
            environment_assessment_sha256=self.environment.assessment_sha256,
        )
        review_item_fields = {
            "case_id": self.case.case_id, "statement_id": self.case.statement_id,
            "statement_version": 1, "candidate_id": self.case.candidate_id,
            "benchmark_result_sha256": self.case.benchmark_result_sha256,
            "evidence_sha256": sha("c"), "review_status": "REVIEW_READY",
            "reproduction_status": "REPRODUCED", "reviewer_count": 2,
            "supporting_reviewers": ("reviewer-a", "reviewer-b"),
            "challenging_reviewers": (), "inconclusive_reviewers": (),
            "rejecting_reviewers": (), "reproduction_run_ids": ("run-a", "run-b"),
            "independent_environment_count": 2, "matching_reproduction_count": 1,
            "unresolved_issues": (), "proof_validity": "NOT_VERIFIED",
            "claim_state_mutated": False,
        }
        self.review_item = CaseReviewReproductionAssessment(
            **{**review_item_fields,
               "assessment_sha256": digest({**review_item_fields, "assessment_sha256": ""})}
        )
        report_fields = {
            "benchmark_id": "millennium-benchmark-v1", "corpus_sha256": sha("d"),
            "benchmark_report_sha256": self.case.benchmark_report_sha256,
            "corpus_evaluation_status": "BENCHMARK_COMPLETE_FOR_REVIEW",
            "assessments": [asdict(self.review_item)], "case_count": 1,
            "review_ready_case_count": 1, "reproduced_case_count": 1,
            "blocked_case_count": 0, "challenged_case_count": 0,
            "rejected_case_count": 0, "proof_validity": "NOT_VERIFIED",
            "claim_state_mutated": False,
        }
        self.review_report = IndependentReviewReproductionReport(
            **{**report_fields, "assessments": (self.review_item,),
               "report_sha256": digest(report_fields)}
        )
        self.case = replace(
            self.case, review_report_sha256=self.review_report.report_sha256
        )

    def assess(self, **overrides):
        args = {
            "workflow_id": "workflow-rh-1", "cases": (self.case,),
            "proof_integrity_assessments": (self.integrity,),
            "attestations": {self.case.attestation_id: self.attestation},
            "replays": (self.replay,), "environments": (self.environment,),
            "review_report": self.review_report,
        }
        args.update(overrides)
        return assess_integrated_proof_acceptance(**args)

    def test_complete_evidence_is_eligible_for_external_review_only(self):
        report = self.assess()
        self.assertEqual(
            report.assessments[0].decision, "ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW"
        )
        self.assertEqual(report.assessments[0].proof_validity, "NOT_VERIFIED")
        self.assertFalse(report.assessments[0].claim_state_mutated)
        validate_integrated_acceptance_registry(
            append_integrated_acceptance_report(IntegratedAcceptanceRegistry(), report)
        )

    def test_missing_integrity_assessment_blocks(self):
        report = self.assess(proof_integrity_assessments=())
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_replay_mismatch_blocks(self):
        from dataclasses import replace
        replay = replace(self.replay, status="REPLAY_MISMATCH")
        fields = asdict(replay)
        observed = fields.pop("result_sha256")
        fields["reasons"] = list(replay.reasons)
        replay = replace(replay, result_sha256=digest(fields))
        report = self.assess(replays=(replay,))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_environment_not_authenticated_blocks(self):
        from dataclasses import replace
        env = replace(self.environment, authenticated=False)
        fields = asdict(env)
        fields["reasons"] = list(env.reasons)
        fields.pop("assessment_sha256")
        env = replace(env, assessment_sha256=digest(fields))
        report = self.assess(environments=(env,))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_statement_digest_mismatch_blocks(self):
        from dataclasses import replace
        payload = replace(self.payload, statement_sha256=sha("e"))
        attestation = SignedKernelAttestation(payload, self.attestation.signature_hmac_sha256)
        report = self.assess(attestations={self.case.attestation_id: attestation})
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_review_challenge_blocks(self):
        from dataclasses import replace
        item = replace(
            self.review_item, review_status="CHALLENGED",
            challenging_reviewers=("reviewer-c",),
        )
        fields = asdict(item)
        fields["assessment_sha256"] = ""
        item = replace(item, assessment_sha256=digest(fields))
        from dataclasses import replace as dc_replace
        rf = {
            "benchmark_id": self.review_report.benchmark_id,
            "corpus_sha256": self.review_report.corpus_sha256,
            "benchmark_report_sha256": self.review_report.benchmark_report_sha256,
            "corpus_evaluation_status": self.review_report.corpus_evaluation_status,
            "assessments": [asdict(item)], "case_count": 1,
            "review_ready_case_count": 0, "reproduced_case_count": 1,
            "blocked_case_count": 0, "challenged_case_count": 1,
            "rejected_case_count": 0, "proof_validity": "NOT_VERIFIED",
            "claim_state_mutated": False,
        }
        report_obj = dc_replace(
            self.review_report, assessments=(item,), review_ready_case_count=0,
            challenged_case_count=1, report_sha256=digest(rf),
        )
        report = self.assess(review_report=report_obj)
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_unresolved_dependencies_block(self):
        from dataclasses import replace
        integrity = replace(self.integrity, unresolved_dependencies=("lemma-x",))
        report = self.assess(proof_integrity_assessments=(integrity,))
        self.assertEqual(report.assessments[0].decision, "BLOCKED")

    def test_duplicate_claim_or_case_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "case IDs"):
            self.assess(cases=(self.case, self.case))

    def test_report_tampering_is_detected(self):
        from dataclasses import replace
        report = self.assess()
        tampered = replace(report, eligible_count=0)
        with self.assertRaises(ValueError):
            append_integrated_acceptance_report(IntegratedAcceptanceRegistry(), tampered)


if __name__ == "__main__":
    unittest.main()
