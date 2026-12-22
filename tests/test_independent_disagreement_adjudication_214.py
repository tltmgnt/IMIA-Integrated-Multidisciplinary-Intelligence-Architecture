"""Synthetic tests for Milestone 214. Trust callbacks are test doubles only."""
import unittest
from dataclasses import replace

from imia.independent_disagreement_adjudication_214 import (
    AdjudicationSubmission, DisagreementCase, ReviewerCredential,
    adjudicate_disagreement, digest, validate_report,
)


class AdjudicationTests(unittest.TestCase):
    def setUp(self):
        self.case = DisagreementCase(
            "case-1", "riemann_hypothesis", "a"*64, "b"*64, "c"*64,
            "formal_statement", "SEMANTIC_MISMATCH", ("evidence:1",),
            "Review whether the formal statements correspond."
        ).sealed()
        self.credentials = {
            rid: ReviewerCredential(rid, org, "mathematical_reviewer", "riemann_hypothesis",
                "authority-"+rid, "key-"+rid, "QUALIFIED",
                "2026-01-01T00:00:00Z", "2028-01-01T00:00:00Z",
                "independence:"+rid, "conflict:"+rid)
            for rid, org in (("r1", "org1"), ("r2", "org2"), ("r3", "org3"))
        }
        self.used = set()
        self.callbacks = dict(
            signature_verifier=lambda s, c: s.signature == "valid",
            reviewer_authorizer=lambda c, case: c.scope == case.problem_id,
            conflict_checker=lambda c, case: False,
            independence_verifier=lambda a, b, case: a.organization_id != b.organization_id,
            nonce_consumer=lambda authority, n: (authority, n) not in self.used and not self.used.add((authority, n)),
        )

    def submission(self, rid="r1", org="org1", decision="UPHELD", nonce="n1", **kw):
        return AdjudicationSubmission(
            self.case.case_sha256, self.case.comparison_sha256,
            self.case.left_bundle_sha256, self.case.right_bundle_sha256,
            rid, org, decision, "reviewed evidence", "d"*64,
            "2026-12-22T12:00:00Z", nonce, "valid", **kw
        )

    def run_case(self, items, **overrides):
        callbacks = {**self.callbacks, **overrides}
        return adjudicate_disagreement(self.case, items, self.credentials, **callbacks)

    def test_two_independent_upheld_consensus(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(report.status, "CONSENSUS_UPHELD")
        self.assertFalse(report.claim_state_mutated)

    def test_two_independent_dismissed_consensus(self):
        report = self.run_case([self.submission(decision="DISMISSED"),
                                self.submission("r2", "org2", "DISMISSED", "n2")])
        self.assertEqual(report.status, "CONSENSUS_DISMISSED")

    def test_same_organization_is_not_independence(self):
        self.credentials["r2"] = replace(self.credentials["r2"], organization_id="org1")
        report = self.run_case([self.submission(), self.submission("r2", "org1", nonce="n2")])
        self.assertEqual(report.status, "AWAITING_REVIEW")

    def test_independence_callback_can_reject_pair(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n2")],
                               independence_verifier=lambda a,b,c: False)
        self.assertEqual(report.status, "AWAITING_REVIEW")

    def test_signature_failure_rejected(self):
        report = self.run_case([replace(self.submission(), signature="bad"),
                                self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(len(report.accepted_submissions), 1)
        self.assertTrue(report.rejected_submissions)

    def test_unqualified_reviewer_rejected(self):
        self.credentials["r1"] = replace(self.credentials["r1"], qualification_status="PENDING")
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(len(report.accepted_submissions), 1)

    def test_conflict_rejected(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n2")],
                               conflict_checker=lambda c, case: c.reviewer_id == "r1")
        self.assertEqual(len(report.accepted_submissions), 1)

    def test_stale_comparison_binding_rejected(self):
        report = self.run_case([replace(self.submission(), comparison_sha256="e"*64),
                                self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(len(report.accepted_submissions), 1)

    def test_bundle_binding_rejected(self):
        report = self.run_case([replace(self.submission(), left_bundle_sha256="e"*64),
                                self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(len(report.accepted_submissions), 1)

    def test_nonce_replay_rejected(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n1")])
        self.assertEqual(len(report.accepted_submissions), 1)

    def test_mixed_decisions_remain_disputed(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", "DISMISSED", "n2")])
        self.assertEqual(report.status, "DISPUTED")
        self.assertEqual(set(report.dissenting_reviewer_ids), {"r1", "r2"})

    def test_inconclusive_is_preserved(self):
        report = self.run_case([self.submission(decision="INCONCLUSIVE"),
                                self.submission("r2", "org2", "UPHELD", "n2")])
        self.assertEqual(report.status, "INCONCLUSIVE")


    def test_credential_expired_at_submission_is_rejected(self):
        self.credentials["r1"] = replace(
            self.credentials["r1"], valid_until="2026-12-01T00:00:00Z")
        report = self.run_case([self.submission(),
                                self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(len(report.accepted_submissions), 1)
        self.assertTrue(any("not valid at submission timestamp" in item
                            for item in report.rejected_submissions))

    def test_nonce_consumption_is_scoped_to_credential_authority(self):
        calls = []
        self.run_case([self.submission()], nonce_consumer=lambda authority, nonce:
                      calls.append((authority, nonce)) or True)
        self.assertEqual(calls, [("authority-r1", "n1")])

    def test_missing_callbacks_fail_closed(self):
        with self.assertRaises(ValueError):
            adjudicate_disagreement(self.case, [], self.credentials)

    def test_report_tampering_detected(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n2")])
        self.assertTrue(validate_report(report))
        with self.assertRaises(ValueError):
            validate_report(replace(report, status="CONSENSUS_DISMISSED"))

    def test_proof_state_never_promoted(self):
        report = self.run_case([self.submission(), self.submission("r2", "org2", nonce="n2")])
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)

    def test_case_tampering_detected(self):
        with self.assertRaises(ValueError):
            replace(self.case, description="altered").validate()


if __name__ == "__main__":
    unittest.main()
