"""Regression tests for UEM-Ω semantic review governance."""
import sys, unittest
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from uem_omega_event_intake import ingest_observation
from uem_omega_semantic_review import SemanticReviewError, review_candidate, verify_review_digest
SHA = "a" * 40

def candidate():
    return ingest_observation({
        "source_id": "sensor-7", "observed_at": "2026-12-31T12:00:00Z",
        "source_trust": "TRUSTED", "severity": "S2",
        "description": "Observed bounded validation failure", "candidate_class": "KNOWN",
        "evidence_refs": ["sha256:artifact-1"],
    })

class SemanticReviewTests(unittest.TestCase):
    def review(self, **overrides):
        args = dict(candidate=candidate(), canonical_event_ids={"E001", "E160"},
                    decision="REVALIDATE", reviewer_id="reviewer:human-1",
                    rationale="Evidence supports further semantic comparison.",
                    evidence_refs=["sha256:artifact-1", "sha256:review-1"],
                    tested_commit_sha=SHA, human_approval_confirmed=True)
        args.update(overrides)
        return review_candidate(**args)

    def test_review_record_integrity_and_nonpromotion(self):
        r = self.review()
        self.assertTrue(verify_review_digest(r))
        self.assertEqual(r.coverage_status, "NOT_ASSESSED")
        self.assertFalse(r.canonical_catalog_mutated)
        self.assertEqual(r.decision, "REVALIDATE")
        self.assertIsNone(r.proposed_canonical_event_id)

    def test_accept_is_review_only_not_catalog_mutation(self):
        r = self.review(decision="ACCEPT", proposed_canonical_event_id="E001")
        self.assertEqual(r.mapping_status, "HUMAN_REVIEW_APPROVED_PROPOSED_MAPPING")
        self.assertEqual(r.proposed_canonical_event_id, "E001")
        self.assertFalse(r.canonical_catalog_mutated)

    def test_accept_rejects_nonexistent_target(self):
        with self.assertRaises(SemanticReviewError):
            self.review(decision="ACCEPT", proposed_canonical_event_id="E999")

    def test_non_accept_rejects_mapping_target(self):
        with self.assertRaises(SemanticReviewError):
            self.review(decision="REVALIDATE", proposed_canonical_event_id="E001")

    def test_quarantined_candidate_rejected(self):
        c = ingest_observation({"source_id":"unknown","observed_at":"2026-12-31T12:00:00Z",
            "source_trust":"UNKNOWN","severity":"S2","description":"unknown",
            "candidate_class":"UNKNOWN","evidence_refs":[]})
        with self.assertRaises(SemanticReviewError): self.review(candidate=c)

    def test_human_approval_required(self):
        with self.assertRaises(SemanticReviewError): self.review(human_approval_confirmed=False)

    def test_evidence_retention_and_uniqueness(self):
        with self.assertRaises(SemanticReviewError): self.review(evidence_refs=["sha256:other"])
        with self.assertRaises(SemanticReviewError):
            self.review(evidence_refs=["sha256:artifact-1","sha256:artifact-1"])

    def test_exact_commit_sha_required(self):
        with self.assertRaises(SemanticReviewError): self.review(tested_commit_sha="main")

    def test_malformed_catalog_ids_rejected(self):
        with self.assertRaises(SemanticReviewError): self.review(canonical_event_ids={"E1"})

    def test_tampered_candidate_rejected(self):
        with self.assertRaises(SemanticReviewError):
            self.review(candidate=replace(candidate(), description="tampered"))

if __name__ == "__main__": unittest.main()
