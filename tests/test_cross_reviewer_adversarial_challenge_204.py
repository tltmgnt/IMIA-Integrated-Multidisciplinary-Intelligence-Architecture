"""Synthetic tests for cross-reviewer adversarial challenge handling (Milestone 204)."""
import hashlib
import unittest

from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.cross_reviewer_adversarial_challenge_204 import (
    AdversarialChallenge, ChallengeAdjudication, assess_adversarial_challenges,
    validate_adversarial_review_report,
)

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()

class ChallengeTests(unittest.TestCase):
    def setUp(self):
        self.problem = OPEN_PROBLEM_IDS[0]
        self.package = sha("exact-proof-package")
        self.verify = lambda key, payload, sig: sig == "valid"
        self.challenge = AdversarialChallenge(
            "c1", self.problem, self.package, "PROOF_STEP_OBJECTION",
            "obligation-7", "Step 7 does not follow from the cited lemma.",
            ("artifact:proof.lean",), "reviewer-a", "university-a",
            "key-a", "nonce-c1", "valid")
    def adjudication(self, ident, org, decision="DISMISSED", challenge_id="c1"):
        return ChallengeAdjudication(
            ident, challenge_id, self.problem, self.package, decision,
            ("Independent rationale and supporting derivation.",),
            "adjudicator-"+ident, org, "key-"+ident, "nonce-"+ident, "valid")

    def assess(self, challenges=None, adjudications=(), verifier=None):
        return assess_adversarial_challenges(
            self.problem, self.package,
            (self.challenge,) if challenges is None else challenges,
            adjudications, trusted_signature_verifier=verifier,
        )
    def test_no_challenges_clear_handoff_but_not_proof(self):
        report=self.assess(challenges=(), verifier=self.verify)
        self.assertTrue(report.certification_handoff_allowed)
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
    def test_open_challenge_blocks(self):
        report=self.assess(verifier=self.verify)
        self.assertFalse(report.certification_handoff_allowed)
        self.assertEqual(report.open_challenge_count,1)
    def test_two_org_dismissal_clears_challenge(self):
        report=self.assess(adjudications=(self.adjudication("a","org-a"),self.adjudication("b","org-b")),verifier=self.verify)
        self.assertEqual(report.dismissed_challenge_count,1)
        self.assertTrue(report.certification_handoff_allowed)
    def test_upheld_challenge_blocks(self):
        report=self.assess(adjudications=(self.adjudication("a","org-a","UPHELD"),self.adjudication("b","org-b","UPHELD")),verifier=self.verify)
        self.assertEqual(report.upheld_challenge_count,1)
        self.assertFalse(report.certification_handoff_allowed)
    def test_disagreement_blocks(self):
        report=self.assess(adjudications=(self.adjudication("a","org-a","UPHELD"),self.adjudication("b","org-b","DISMISSED")),verifier=self.verify)
        self.assertEqual(report.disputed_challenge_count,1)
        self.assertFalse(report.certification_handoff_allowed)
    def test_inconclusive_blocks(self):
        report=self.assess(adjudications=(self.adjudication("a","org-a","INCONCLUSIVE"),self.adjudication("b","org-b","INCONCLUSIVE")),verifier=self.verify)
        self.assertEqual(report.disputed_challenge_count,1)
    def test_one_adjudicator_insufficient(self):
        report=self.assess(adjudications=(self.adjudication("a","org-a"),),verifier=self.verify)
        self.assertEqual(report.open_challenge_count,1)
    def test_same_org_insufficient(self):
        report=self.assess(adjudications=(self.adjudication("a","org-a"),self.adjudication("b","org-a")),verifier=self.verify)
        self.assertEqual(report.open_challenge_count,1)
    def test_missing_verifier_fails_closed(self):
        report=self.assess(verifier=None)
        self.assertEqual(report.assessments[0].status,"UNVERIFIED_CHALLENGE")
    def test_bad_challenge_signature_fails_closed(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"signature":"bad"})
        report=self.assess(challenges=(bad,),verifier=self.verify)
        self.assertEqual(report.open_challenge_count,1)
    def test_bad_adjudication_signature_not_counted(self):
        a=self.adjudication("a","org-a")
        b=ChallengeAdjudication(**{**self.adjudication("b","org-b").__dict__,"signature":"bad"})
        report=self.assess(adjudications=(a,b),verifier=self.verify)
        self.assertEqual(report.open_challenge_count,1)
    def test_package_mismatch_rejected(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"package_sha256":sha("other")})
        with self.assertRaises(ValueError): self.assess(challenges=(bad,),verifier=self.verify)
    def test_problem_mismatch_rejected(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"problem_id":OPEN_PROBLEM_IDS[1]})
        with self.assertRaises(ValueError): self.assess(challenges=(bad,),verifier=self.verify)
    def test_duplicate_challenge_id_rejected(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"reviewer_id":"reviewer-b","nonce":"nonce-b"})
        with self.assertRaises(ValueError): self.assess(challenges=(self.challenge,bad),verifier=self.verify)
    def test_duplicate_challenger_rejected(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"challenge_id":"c2","nonce":"nonce-c2"})
        with self.assertRaises(ValueError): self.assess(challenges=(self.challenge,bad),verifier=self.verify)
    def test_replayed_challenge_nonce_rejected(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"challenge_id":"c2","reviewer_id":"reviewer-b"})
        with self.assertRaises(ValueError): self.assess(challenges=(self.challenge,bad),verifier=self.verify)
    def test_unknown_adjudication_reference_rejected(self):
        with self.assertRaises(ValueError): self.assess(adjudications=(self.adjudication("a","org-a",challenge_id="unknown"),),verifier=self.verify)
    def test_duplicate_adjudicator_rejected(self):
        a=self.adjudication("a","org-a")
        b=ChallengeAdjudication(**{**self.adjudication("b","org-b").__dict__,"adjudicator_id":a.adjudicator_id})
        with self.assertRaises(ValueError): self.assess(adjudications=(a,b),verifier=self.verify)
    def test_duplicate_adjudication_nonce_rejected(self):
        a=self.adjudication("a","org-a")
        b=ChallengeAdjudication(**{**self.adjudication("b","org-b").__dict__,"nonce":a.nonce})
        with self.assertRaises(ValueError): self.assess(adjudications=(a,b),verifier=self.verify)
    def test_cross_problem_adjudication_rejected(self):
        a=ChallengeAdjudication(**{**self.adjudication("a","org-a").__dict__,"problem_id":OPEN_PROBLEM_IDS[1]})
        with self.assertRaises(ValueError): self.assess(adjudications=(a,),verifier=self.verify)
    def test_dismissal_requires_findings(self):
        a=ChallengeAdjudication(**{**self.adjudication("a","org-a").__dict__,"findings":()})
        with self.assertRaises(ValueError): self.assess(adjudications=(a,),verifier=self.verify)
    def test_invalid_challenge_type_rejected(self):
        bad=AdversarialChallenge(**{**self.challenge.__dict__,"challenge_type":"VOTE"})
        with self.assertRaises(ValueError): self.assess(challenges=(bad,),verifier=self.verify)
    def test_report_digest_validation(self):
        report=self.assess(verifier=self.verify)
        self.assertTrue(validate_adversarial_review_report(report))
    def test_tampered_report_rejected(self):
        report=self.assess(verifier=self.verify)
        bad=type(report)(**{**report.__dict__,"open_challenge_count":0})
        with self.assertRaises(ValueError): validate_adversarial_review_report(bad)
    def test_proof_state_never_promoted(self):
        report=self.assess(challenges=(),verifier=self.verify)
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
    def test_exception_from_verifier_fails_closed(self):
        report=self.assess(verifier=lambda *args: (_ for _ in ()).throw(RuntimeError("trust unavailable")))
        self.assertFalse(report.certification_handoff_allowed)

if __name__ == "__main__":
    unittest.main()
