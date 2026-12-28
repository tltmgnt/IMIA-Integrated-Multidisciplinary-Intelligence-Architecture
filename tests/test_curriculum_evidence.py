from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_curriculum_evidence import validate_manifest  # noqa: E402


def valid_manifest():
    return {
        "schema_version": "1.2.0",
        "record_type": "curriculum_evidence_intake",
        "recorded_at_utc": "2026-12-28T00:00:00+00:00",
        "repository": "owner/repo",
        "event": "workflow_run",
        "workflow": {
            "name": "Curriculum Evidence Intake",
            "ref": "owner/repo/.github/workflows/curriculum-evidence.yml@refs/heads/main",
            "workflow_definition_sha": "a" * 40,
            "run_id": 123,
            "run_attempt": 1,
            "url": "https://github.com/owner/repo/actions/runs/123",
        },
        "source": {
            "ref": "feature",
            "commit_sha": "b" * 40,
            "baseline_sha": "c" * 40,
            "baseline_is_ancestor": True,
            "parents": ["c" * 40],
            "subject": "test",
            "changed_paths_in_target_commit": ["src/main.rs"],
            "changed_paths_from_base": ["src/main.rs"],
            "change_scope": "pull_request_diff_from_base",
        },
        "pull_request_number": 7,
        "completed_parent_workflow": {
            "workflow_id": 1,
            "run_id": 122,
            "run_attempt": 1,
            "name": "CI",
            "conclusion": "failure",
            "classification": "FAILED",
            "url": "https://github.com/owner/repo/actions/runs/122",
            "jobs": [{
                "id": 9, "name": "lean", "status": "completed",
                "conclusion": "failure", "url": "https://github.com/owner/repo/actions/runs/122",
                "steps": [{"name": "lake build", "status": "completed", "conclusion": "failure"}],
            }],
            "artifacts": [{"id": 4, "name": "lean-logs", "expired": False}],
        },
        "parent_evidence_collection": {"status": "COMPLETE", "errors": []},
        "environment": {"runner_os": "test"},
        "intake_commands": ["git show <sha>"],
        "interpretation": {
            "intake_status": "RECORDED",
            "parent_workflow_status": "FAILED",
            "verification_status": "NOT_ASSESSED_BY_THIS_INTAKE_WORKFLOW",
            "claim_promotion": "NOT_AUTHORIZED",
            "note": "Provenance only.",
        },
    }


class CurriculumEvidenceManifestTests(unittest.TestCase):
    def test_valid_manifest_passes(self):
        self.assertEqual(validate_manifest(valid_manifest()), [])

    def test_missing_job_conclusion_is_rejected(self):
        manifest = valid_manifest()
        del manifest["completed_parent_workflow"]["jobs"][0]["conclusion"]
        self.assertTrue(any("conclusion" in error for error in validate_manifest(manifest)))

    def test_invalid_commit_sha_is_rejected(self):
        manifest = valid_manifest()
        manifest["source"]["commit_sha"] = "not-a-sha"
        self.assertTrue(any("commit_sha" in error for error in validate_manifest(manifest)))

    def test_unknown_parent_classification_is_rejected(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["classification"] = "ASSURED"
        self.assertTrue(any("classification" in error for error in validate_manifest(manifest)))

    def test_intake_cannot_promote_claims(self):
        manifest = valid_manifest()
        manifest["interpretation"]["claim_promotion"] = "AUTHORIZED"
        self.assertTrue(any("claim promotion" in error for error in validate_manifest(manifest)))

    def test_partial_parent_evidence_remains_explicit(self):
        manifest = copy.deepcopy(valid_manifest())
        manifest["completed_parent_workflow"]["artifacts"] = []
        manifest["parent_evidence_collection"] = {
            "status": "PARTIAL", "errors": ["artifact listing unavailable"]
        }
        self.assertEqual(validate_manifest(manifest), [])

    def test_complete_collection_without_jobs_is_rejected(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["jobs"] = []
        self.assertTrue(any("job records" in error for error in validate_manifest(manifest)))

    def test_non_ancestor_baseline_cannot_claim_full_diff(self):
        manifest = valid_manifest()
        manifest["source"]["baseline_is_ancestor"] = False
        manifest["source"]["changed_paths_from_base"] = ["src/main.rs"]
        self.assertTrue(any("non-ancestor" in error for error in validate_manifest(manifest)))

    def test_unknown_baseline_cannot_claim_full_diff(self):
        manifest = valid_manifest()
        manifest["source"]["baseline_is_ancestor"] = None
        manifest["source"]["changed_paths_from_base"] = ["src/main.rs"]
        self.assertTrue(any("baseline ancestry" in error for error in validate_manifest(manifest)))

    def test_partial_collection_requires_error(self):
        manifest = valid_manifest()
        manifest["parent_evidence_collection"] = {"status": "PARTIAL", "errors": []}
        self.assertTrue(any("explain its errors" in error for error in validate_manifest(manifest)))

    def test_cancelled_parent_is_not_success(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["conclusion"] = "cancelled"
        manifest["completed_parent_workflow"]["classification"] = "CANCELLED"
        manifest["interpretation"]["parent_workflow_status"] = "CANCELLED"
        self.assertEqual(validate_manifest(manifest), [])

    def test_skipped_parent_job_is_preserved_as_non_success(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["jobs"][0]["conclusion"] = "skipped"
        self.assertEqual(validate_manifest(manifest), [])

    def test_expired_artifact_is_explicit_metadata_not_proof(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["artifacts"][0]["expired"] = True
        self.assertEqual(validate_manifest(manifest), [])

    def test_null_job_conclusion_is_allowed_for_incomplete_job(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["jobs"][0]["conclusion"] = None
        self.assertEqual(validate_manifest(manifest), [])

    def test_parent_success_is_never_promoted_to_unrestricted_success(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["conclusion"] = "success"
        manifest["completed_parent_workflow"]["classification"] = "FAILED"
        self.assertTrue(any("successful parent conclusion" in error for error in validate_manifest(manifest)))

    def test_parent_run_cannot_claim_not_applicable_collection(self):
        manifest = valid_manifest()
        manifest["parent_evidence_collection"] = {"status": "NOT_APPLICABLE", "errors": []}
        self.assertTrue(any("cannot have NOT_APPLICABLE" in error for error in validate_manifest(manifest)))

    def test_missing_parent_run_requires_not_applicable_collection(self):
        manifest = valid_manifest()
        manifest["completed_parent_workflow"]["run_id"] = None
        manifest["completed_parent_workflow"]["conclusion"] = None
        manifest["completed_parent_workflow"]["classification"] = "NOT_APPLICABLE_OR_NOT_A_WORKFLOW_RUN_EVENT"
        manifest["completed_parent_workflow"]["jobs"] = []
        manifest["parent_evidence_collection"] = {"status": "COMPLETE", "errors": []}
        self.assertTrue(any("missing parent workflow run" in error for error in validate_manifest(manifest)))


if __name__ == "__main__":
    unittest.main()
