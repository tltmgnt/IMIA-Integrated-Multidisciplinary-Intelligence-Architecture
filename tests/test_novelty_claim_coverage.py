from __future__ import annotations
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_novelty_claim_coverage import audit

class NoveltyClaimCoverageTests(unittest.TestCase):
    def test_flags_missing_paths_and_unverified_ci_without_promoting_claim(self):
        path_map = {"clusters": [{
            "id": "N-001", "title": "Example", "cited_paths": ["src/a.py"],
            "existing_paths": [], "missing_paths": ["src/a.py"],
            "referenced_pr_numbers": [9],
        }]}
        github = {"clusters": [{
            "id": "N-001", "pull_requests": [{
                "number": 9, "metadata_state": "AVAILABLE", "head_sha": "a" * 40,
                "merged": True, "merge_commit_sha": "b" * 40,
                "head_checks": {"state": "SUCCESS"},
                "merge_checks": {"state": "PENDING"},
            }]
        }]}
        row = audit(path_map, github)["clusters"][0]
        self.assertIn("CITED_SOURCE_PATH_MISSING", row["coverage_flags"])
        self.assertIn("MERGE_CHECKS_PENDING", row["coverage_flags"])
        self.assertEqual(row["coverage_state"], "STRUCTURAL_GAPS")
        self.assertEqual(row["claim_to_source_semantics"], "NOT_ASSESSED")
        self.assertEqual(row["scientific_validity"], "NOT_ASSESSED")

    def test_marks_no_pr_metadata_as_gap(self):
        path_map = {"clusters": [{
            "id": "N-002", "title": "No PR", "cited_paths": [],
            "existing_paths": [], "missing_paths": [], "referenced_pr_numbers": [10],
        }]}
        row = audit(path_map)["clusters"][0]
        self.assertIn("NO_SOURCE_PATH_CITED", row["coverage_flags"])
        self.assertIn("GITHUB_METADATA_NOT_PROVIDED", row["coverage_flags"])

    def test_structurally_mapped_is_not_claim_verified(self):
        path_map = {"clusters": [{
            "id": "N-003", "title": "Mapped", "cited_paths": ["src/b.py"],
            "existing_paths": ["src/b.py"], "missing_paths": [], "referenced_pr_numbers": [11],
        }]}
        github = {"clusters": [{
            "id": "N-003", "pull_requests": [{
                "number": 11, "metadata_state": "AVAILABLE", "head_sha": "c" * 40,
                "merged": False, "head_checks": {"state": "SUCCESS"},
            }]
        }]}
        row = audit(path_map, github)["clusters"][0]
        self.assertEqual(row["coverage_state"], "STRUCTURALLY_MAPPED")
        self.assertEqual(row["implementation_correctness"], "NOT_ASSESSED")
        self.assertEqual(row["prior_art_novelty"], "NOT_ASSESSED")

if __name__ == "__main__":
    unittest.main()
