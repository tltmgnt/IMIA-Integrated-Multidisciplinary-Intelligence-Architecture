import unittest
from datetime import datetime, timezone

from imia.autonomous_scientific_result_adjudication import (
    AutonomousScientificResultAdjudicator, ScientificAdjudicationError, _digest
)


def package(state="VERIFIED_EVIDENCE_PENDING_ADJUDICATION"):
    return {"schema": "imia.autonomous-experimental-evidence-verification/1.0",
        "report_id": "m39-report-1",
        "upstream": {"m38_execution_report_id": "m38-report-1", "m38_execution_report_digest": "a" * 64},
        "adjudication": {"state": state, "scientific_claim_accepted": False,
                         "hypothesis_updated": False, "tect_x_transition_authorized": False}}


def inputs(decision="SUPPORT", state="VERIFIED_EVIDENCE_PENDING_ADJUDICATION"):
    p = package(state)
    digest = _digest(p)
    reviewers = [{"reviewer_id": f"reviewer-{i}", "qualification": "domain scientist",
        "role": "independent reviewer", "decision": decision, "rationale": "Evidence reviewed against protocol.",
        "reviewed_at": f"2026-01-0{i}T10:00:00Z", "conflict_of_interest": "NONE_DECLARED",
        "package_digest": digest, "attestation": "I attest this review."} for i in (1, 2)]
    authority = {"authority_id": "chair-1", "role": "authorized adjudication chair",
        "authorization_basis": "Research governance charter section 4", "authorized": True,
        "decision": decision, "package_digest": digest, "approved_at": "2026-01-03T10:00:00Z",
        "attestation": "I authorize this adjudication."}
    return p, reviewers, authority


class TestM40Adjudication(unittest.TestCase):
    def setUp(self):
        self.engine = AutonomousScientificResultAdjudicator()
        self.p, self.reviewers, self.authority = inputs()

    def run_case(self, **changes):
        args = {"m39_package": self.p, "reviewer_decisions": self.reviewers,
                "adjudication_authority": self.authority, "now": datetime(2026, 1, 4, tzinfo=timezone.utc)}
        args.update(changes)
        return self.engine.adjudicate(**args)

    def test_unanimous_quorum_supports(self):
        r = self.run_case()
        self.assertEqual(r["decision"], "SUPPORT")
        self.assertEqual(r["tect_x_transition"]["to"], "SUPPORTED")
        self.assertTrue(r["governance"]["scientific_claim_accepted"])
        self.assertFalse(r["governance"]["automatic_acceptance"])

    def test_support_requires_m39_complete(self):
        p, reviewers, authority = inputs(state="INCOMPLETE")
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(m39_package=p, reviewer_decisions=reviewers, adjudication_authority=authority)

    def test_reject_transition(self):
        p, reviewers, authority = inputs("REJECT")
        r = self.run_case(m39_package=p, reviewer_decisions=reviewers, adjudication_authority=authority)
        self.assertEqual(r["tect_x_transition"]["to"], "REJECTED")
        self.assertFalse(r["governance"]["scientific_claim_accepted"])

    def test_inconclusive_transition(self):
        p, reviewers, authority = inputs("INCONCLUSIVE")
        r = self.run_case(m39_package=p, reviewer_decisions=reviewers, adjudication_authority=authority)
        self.assertEqual(r["tect_x_transition"]["to"], "INCONCLUSIVE")

    def test_further_testing_transition(self):
        p, reviewers, authority = inputs("FURTHER_TESTING")
        r = self.run_case(m39_package=p, reviewer_decisions=reviewers, adjudication_authority=authority)
        self.assertEqual(r["tect_x_transition"]["to"], "FURTHER TESTING")

    def test_minimum_two_reviewers(self):
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=self.reviewers[:1])

    def test_configurable_quorum_three(self):
        p, reviewers, authority = inputs()
        reviewers.append(dict(reviewers[0], reviewer_id="reviewer-3", reviewed_at="2026-01-03T10:00:00Z"))
        r = self.run_case(reviewer_decisions=reviewers, minimum_reviewers=3)
        self.assertEqual(r["reviewer_quorum"]["received"], 3)

    def test_duplicate_reviewer_rejected(self):
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=self.reviewers + [self.reviewers[0]])

    def test_disagreement_prevents_transition(self):
        reviews = [dict(self.reviewers[0]), dict(self.reviewers[1], decision="REJECT")]
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=reviews)

    def test_missing_conflict_declaration_rejected(self):
        reviews = [dict(x) for x in self.reviewers]
        reviews[0]["conflict_of_interest"] = "NOT_DISCLOSED"
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=reviews)

    def test_conflict_declared_rejected(self):
        reviews = [dict(x) for x in self.reviewers]
        reviews[0]["conflict_of_interest"] = "POTENTIAL_CONFLICT"
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=reviews)

    def test_wrong_package_digest_rejected(self):
        reviews = [dict(x) for x in self.reviewers]
        reviews[0]["package_digest"] = "b" * 64
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=reviews)

    def test_authority_required(self):
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(adjudication_authority=None)

    def test_authority_must_be_authorized(self):
        authority = dict(self.authority, authorized=False)
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(adjudication_authority=authority)

    def test_authority_decision_must_match(self):
        authority = dict(self.authority, decision="REJECT")
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(adjudication_authority=authority)

    def test_authority_must_be_separate_from_reviewers(self):
        authority = dict(self.authority, authority_id="reviewer-1")
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(adjudication_authority=authority)

    def test_authority_must_bind_package_digest(self):
        authority = dict(self.authority, package_digest="c" * 64)
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(adjudication_authority=authority)

    def test_only_under_review_can_transition(self):
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(prior_tectx_state="PROPOSED")

    def test_m39_schema_required(self):
        p = dict(self.p, schema="wrong")
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(m39_package=p)

    def test_m39_must_not_preaccept_claim(self):
        p = dict(self.p, adjudication=dict(self.p["adjudication"], scientific_claim_accepted=True))
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(m39_package=p)

    def test_m39_must_not_preauthorize_transition(self):
        p = dict(self.p, adjudication=dict(self.p["adjudication"], tect_x_transition_authorized=True))
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(m39_package=p)

    def test_m38_digest_required(self):
        p = dict(self.p, upstream=dict(self.p["upstream"], m38_execution_report_digest="bad"))
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(m39_package=p)

    def test_reviewer_attestation_required(self):
        reviews = [dict(x) for x in self.reviewers]
        reviews[0]["attestation"] = ""
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=reviews)

    def test_reviewer_rationale_required(self):
        reviews = [dict(x) for x in self.reviewers]
        reviews[0]["rationale"] = ""
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(reviewer_decisions=reviews)

    def test_ledger_integrity(self):
        self.run_case()
        result = self.engine.verify_ledger()
        self.assertTrue(result["valid"])
        self.assertEqual(result["records"], 1)

    def test_ledger_append_only(self):
        self.run_case()
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM scientific_adjudications")

    def test_output_binds_m39_and_m38(self):
        r = self.run_case()
        self.assertEqual(r["upstream"]["m39_report_id"], "m39-report-1")
        self.assertEqual(r["upstream"]["m38_execution_report_id"], "m38-report-1")

    def test_no_signature_authenticity_overclaim(self):
        r = self.run_case()
        self.assertFalse(r["governance"]["identity_and_attestation_authenticity_independently_verified"])

    def test_bad_minimum_quorum_rejected(self):
        with self.assertRaises(ScientificAdjudicationError):
            self.run_case(minimum_reviewers=1)


if __name__ == "__main__":
    unittest.main()
