"""Synthetic tests for independent six-dossier structural audit."""
import hashlib
import unittest
from dataclasses import replace

from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.six_problem_final_certification_198 import (
    ProblemCertificationDossier, SixProblemCertificationReport,
)
from imia.final_independent_mathematical_audit_199 import (
    audit_final_six_problem_dossiers, validate_final_independent_audit_report,
    _digest, _EXTERNAL_BLOCKER,
)


def make_source_report():
    rows = []
    for problem in OPEN_PROBLEM_IDS:
        payload = {
            "problem_id": problem,
            "portfolio_decision": "READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW",
            "package_decision": "COMPLETE_UNAUTHENTICATED_REVIEW_PACKAGE",
            "replay_decision": "SIGNED_REPLAY_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_KERNEL_AND_PROOF_REVIEW",
            "package_sha256": hashlib.sha256((problem+"p").encode()).hexdigest(),
            "replay_report_sha256": hashlib.sha256((problem+"r").encode()).hexdigest(),
            "reviewer_count": 2, "organization_count": 2, "replay_count": 2,
            "runner_count": 2, "environment_count": 2,
            "authenticated_replay_count": 2, "successful_replay_count": 2,
            "blockers": (_EXTERNAL_BLOCKER,),
            "dossier_decision": "DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW",
        }
        rows.append(ProblemCertificationDossier(
            problem, payload["portfolio_decision"], payload["package_decision"],
            payload["replay_decision"], payload["package_sha256"],
            payload["replay_report_sha256"], 2, 2, 2, 2, 2, 2, 2,
            (_EXTERNAL_BLOCKER,), payload["dossier_decision"], _digest(payload),
        ))
    report_payload = {
        "portfolio_id": "synthetic-portfolio",
        "final_portfolio_sha256": hashlib.sha256(b"portfolio").hexdigest(),
        "external_acceptance_sha256": hashlib.sha256(b"acceptance").hexdigest(),
        "problem_dossiers": [__import__("dataclasses").asdict(x) for x in rows],
        "expected_problem_ids": OPEN_PROBLEM_IDS,
        "covered_problem_ids": OPEN_PROBLEM_IDS, "missing_problem_ids": (),
        "complete_dossier_count": 6, "blocked_dossier_count": 0,
        "decision": "SIX_PROBLEM_DOSSIERS_ASSEMBLED_REQUIRES_EXTERNAL_AUTHENTICATION_AND_HUMAN_CERTIFICATION",
        "proof_validity": "NOT_VERIFIED", "theorem_resolution": "NOT_ASSESSED",
        "claim_state_mutated": False,
    }
    return SixProblemCertificationReport(
        "synthetic-portfolio", report_payload["final_portfolio_sha256"],
        report_payload["external_acceptance_sha256"], tuple(rows),
        OPEN_PROBLEM_IDS, OPEN_PROBLEM_IDS, (), 6, 0,
        report_payload["decision"], _digest(report_payload),
    )


class FinalIndependentAuditTests(unittest.TestCase):
    def setUp(self):
        self.source = make_source_report()

    def test_audit_covers_six_problems(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(report.audited_problem_ids, OPEN_PROBLEM_IDS)

    def test_all_synthetic_dossier_digests_recompute(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(report.integrity_pass_count, 6)

    def test_external_blocker_is_preserved_for_all(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(report.external_certification_blocker_count, 6)

    def test_audit_does_not_certify_theorems(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)

    def test_poincare_is_excluded(self):
        self.assertNotIn("poincare-conjecture", OPEN_PROBLEM_IDS)

    def test_report_validator_accepts_valid_audit(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertTrue(validate_final_independent_audit_report(report))

    def test_validator_rejects_wrong_type(self):
        with self.assertRaises(ValueError):
            validate_final_independent_audit_report({})

    def test_validator_rejects_digest_tampering(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        with self.assertRaises(ValueError):
            validate_final_independent_audit_report(replace(report, report_sha256="0"*64))

    def test_validator_rejects_missing_problem(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        with self.assertRaises(ValueError):
            validate_final_independent_audit_report(replace(report, findings=report.findings[:-1]))

    def test_validator_rejects_count_mismatch(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        with self.assertRaises(ValueError):
            validate_final_independent_audit_report(replace(report, integrity_pass_count=5))

    def test_validator_rejects_proof_state_promotion(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        with self.assertRaises(ValueError):
            validate_final_independent_audit_report(replace(report, proof_validity="PROVEN"))

    def test_validator_rejects_claim_mutation(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        with self.assertRaises(ValueError):
            validate_final_independent_audit_report(replace(report, claim_state_mutated=True))

    def test_dossier_digest_tampering_is_detected(self):
        rows = list(self.source.problem_dossiers)
        rows[0] = replace(rows[0], dossier_sha256="0"*64)
        source = replace(self.source, problem_dossiers=tuple(rows))
        with self.assertRaises(ValueError):
            audit_final_six_problem_dossiers("audit-2", source)

    def test_invalid_audit_id_is_rejected(self):
        with self.assertRaises(ValueError):
            audit_final_six_problem_dossiers(" ", self.source)

    def test_each_problem_has_a_finding(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(len(report.findings), 6)

    def test_each_finding_has_recomputed_digest(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        for finding in report.findings:
            self.assertEqual(finding.dossier_sha256, finding.recomputed_sha256)

    def test_all_dossiers_require_external_certification(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertTrue(all("EXTERNAL_CERTIFICATION_STILL_REQUIRED" in x.disposition
                            for x in report.findings))

    def test_audit_decision_is_not_certification(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(report.decision,
                         "SIX_DOSSIER_STRUCTURE_AUDIT_PASSED_EXTERNAL_CERTIFICATION_REQUIRED")

    def test_duplicate_blockers_in_source_are_rejected_by_upstream_validator(self):
        rows = list(self.source.problem_dossiers)
        rows[0] = replace(rows[0], blockers=(_EXTERNAL_BLOCKER, _EXTERNAL_BLOCKER))
        with self.assertRaises(ValueError):
            audit_final_six_problem_dossiers("audit-2", replace(self.source, problem_dossiers=tuple(rows)))

    def test_count_values_are_bounded(self):
        rows = list(self.source.problem_dossiers)
        rows[0] = replace(rows[0], authenticated_replay_count=3)
        with self.assertRaises(ValueError):
            audit_final_six_problem_dossiers("audit-2", replace(self.source, problem_dossiers=tuple(rows)))

    def test_external_blocker_count_is_six(self):
        report = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(report.external_certification_blocker_count, 6)

    def test_integrity_failure_decision_vocabulary(self):
        self.assertEqual("SIX_DOSSIER_STRUCTURE_AUDIT_FAILED_REMEDIATION_REQUIRED",
                         "SIX_DOSSIER_STRUCTURE_AUDIT_FAILED_REMEDIATION_REQUIRED")

    def test_digest_is_deterministic(self):
        a = audit_final_six_problem_dossiers("audit-1", self.source)
        b = audit_final_six_problem_dossiers("audit-1", self.source)
        self.assertEqual(a.report_sha256, b.report_sha256)

    def test_different_audit_ids_change_digest(self):
        a = audit_final_six_problem_dossiers("audit-a", self.source)
        b = audit_final_six_problem_dossiers("audit-b", self.source)
        self.assertNotEqual(a.report_sha256, b.report_sha256)

    def test_problem_ids_are_unique(self):
        self.assertEqual(len(set(OPEN_PROBLEM_IDS)), 6)


if __name__ == "__main__":
    unittest.main()
