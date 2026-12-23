import unittest
from imia.autonomous_scientific_evidence_registry import (
    ClaimStatus, EvidenceArtifact, EvidenceKind, Review, ReviewDecision,
    ScientificClaim, ScientificEvidenceRegistry
)

def artifact(identifier="e1",kind=EvidenceKind.OBSERVATION):
    return EvidenceArtifact(identifier,kind,"M44","record-"+identifier,
                            "sha256:"+identifier,"prov:"+identifier,
                            ("caller-supplied provenance",))

def prepared():
    r=ScientificEvidenceRegistry({"reviewer-a","reviewer-b","reviewer-c"})
    r.register_claim(ScientificClaim("c1","Claim under investigation"))
    r.register_evidence(artifact())
    snap=r.link_evidence("c1","e1")
    r.submit_for_review("c1")
    return r,snap

class EvidenceRegistryTests(unittest.TestCase):
    def test_register_claim(self):
        r=ScientificEvidenceRegistry(set())
        self.assertTrue(r.register_claim(ScientificClaim("c","A claim")))
    def test_duplicate_claim(self):
        r=ScientificEvidenceRegistry(set()); r.register_claim(ScientificClaim("c","A"))
        with self.assertRaises(ValueError): r.register_claim(ScientificClaim("c","B"))
    def test_register_artifact(self):
        r=ScientificEvidenceRegistry(set()); self.assertTrue(r.register_evidence(artifact()))
    def test_duplicate_artifact(self):
        r=ScientificEvidenceRegistry(set()); r.register_evidence(artifact())
        with self.assertRaises(ValueError): r.register_evidence(artifact())
    def test_link_evidence(self):
        r=ScientificEvidenceRegistry(set()); r.register_claim(ScientificClaim("c","A"))
        r.register_evidence(artifact()); self.assertTrue(r.link_evidence("c","e1"))
    def test_unknown_claim_link_rejected(self):
        r=ScientificEvidenceRegistry(set()); r.register_evidence(artifact())
        with self.assertRaises(KeyError): r.link_evidence("missing","e1")
    def test_unknown_artifact_link_rejected(self):
        r=ScientificEvidenceRegistry(set()); r.register_claim(ScientificClaim("c","A"))
        with self.assertRaises(KeyError): r.link_evidence("c","missing")
    def test_duplicate_link_rejected(self):
        r=ScientificEvidenceRegistry(set()); r.register_claim(ScientificClaim("c","A"))
        r.register_evidence(artifact()); r.link_evidence("c","e1")
        with self.assertRaises(ValueError): r.link_evidence("c","e1")
    def test_review_requires_evidence(self):
        r=ScientificEvidenceRegistry(set()); r.register_claim(ScientificClaim("c","A"))
        with self.assertRaises(ValueError): r.submit_for_review("c")
    def test_submission_sets_under_review(self):
        r,s=prepared(); self.assertEqual(r.get_claim("c1").status,ClaimStatus.UNDER_REVIEW)
    def test_unauthorized_reviewer_rejected(self):
        r,s=prepared()
        with self.assertRaises(PermissionError):
            r.add_review("c1",Review("intruder",ReviewDecision.SUPPORT,"ok",r.evidence_snapshot_digest("c1")))
    def test_stale_snapshot_rejected(self):
        r,s=prepared()
        with self.assertRaises(ValueError):
            r.add_review("c1",Review("reviewer-a",ReviewDecision.SUPPORT,"ok","stale"))
    def test_duplicate_reviewer_rejected(self):
        r,s=prepared(); snap=r.evidence_snapshot_digest("c1")
        review=Review("reviewer-a",ReviewDecision.SUPPORT,"ok",snap)
        r.add_review("c1",review)
        with self.assertRaises(ValueError): r.add_review("c1",review)
    def test_one_review_insufficient(self):
        r,s=prepared(); snap=r.evidence_snapshot_digest("c1")
        r.add_review("c1",Review("reviewer-a",ReviewDecision.SUPPORT,"ok",snap))
        with self.assertRaises(ValueError): r.reconcile("c1")
    def test_two_concordant_reviews_support(self):
        r,s=prepared(); snap=r.evidence_snapshot_digest("c1")
        for reviewer in ("reviewer-a","reviewer-b"):
            r.add_review("c1",Review(reviewer,ReviewDecision.SUPPORT,"reviewed",snap))
        self.assertEqual(r.reconcile("c1").resulting_status,ClaimStatus.SUPPORTED)
    def test_disagreement_does_not_reconcile(self):
        r,s=prepared(); snap=r.evidence_snapshot_digest("c1")
        r.add_review("c1",Review("reviewer-a",ReviewDecision.SUPPORT,"yes",snap))
        r.add_review("c1",Review("reviewer-b",ReviewDecision.REJECT,"no",snap))
        with self.assertRaises(ValueError): r.reconcile("c1")
        self.assertEqual(r.get_claim("c1").status,ClaimStatus.UNDER_REVIEW)
    def test_inconclusive_decision(self):
        r,s=prepared(); snap=r.evidence_snapshot_digest("c1")
        for reviewer in ("reviewer-a","reviewer-b"):
            r.add_review("c1",Review(reviewer,ReviewDecision.INCONCLUSIVE,"unclear",snap))
        self.assertEqual(r.reconcile("c1").resulting_status,ClaimStatus.INCONCLUSIVE)
    def test_further_testing_decision(self):
        r,s=prepared(); snap=r.evidence_snapshot_digest("c1")
        for reviewer in ("reviewer-a","reviewer-b"):
            r.add_review("c1",Review(reviewer,ReviewDecision.FURTHER_TESTING,"more data",snap))
        self.assertEqual(r.reconcile("c1").resulting_status,ClaimStatus.FURTHER_TESTING)
    def test_linked_evidence_retrieval(self):
        r,s=prepared(); self.assertEqual(len(r.linked_evidence("c1")),1)
    def test_audit_chain(self):
        r,s=prepared(); self.assertTrue(r.verify_audit_chain())

if __name__=="__main__": unittest.main()
