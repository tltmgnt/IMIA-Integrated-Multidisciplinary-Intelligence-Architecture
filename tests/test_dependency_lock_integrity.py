from __future__ import annotations

import unittest

from imia.dependency_lock_integrity import verify_dependency_lock_artifact


class DependencyLockIntegrityTests(unittest.TestCase):
    def test_identical_source_and_archived_lockfile_pass(self):
        content = b'version = 3\n[[package]]\nname = "fixture"\n'
        result = verify_dependency_lock_artifact(content, content)
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "MATCH")
        self.assertEqual(result["source_sha256"], result["archived_sha256"])

    def test_tampered_archived_lockfile_fails_closed(self):
        source = b'package = "trusted-version"\n'
        archived = b'package = "changed-version"\n'
        result = verify_dependency_lock_artifact(source, archived)
        self.assertFalse(result["valid"])
        self.assertEqual(result["status"], "DIGEST_MISMATCH")
        self.assertNotEqual(result["source_sha256"], result["archived_sha256"])

    def test_missing_source_lockfile_fails_closed(self):
        result = verify_dependency_lock_artifact(None, b"archive")
        self.assertFalse(result["valid"])
        self.assertEqual(result["status"], "MISSING_SOURCE_LOCK")

    def test_missing_archive_fails_closed(self):
        result = verify_dependency_lock_artifact(b"source", None)
        self.assertFalse(result["valid"])
        self.assertEqual(result["status"], "MISSING_ARCHIVED_LOCK")

    def test_non_bytes_inputs_fail_closed(self):
        result = verify_dependency_lock_artifact("source", b"archive")  # type: ignore[arg-type]
        self.assertFalse(result["valid"])
        self.assertEqual(result["status"], "INVALID_SOURCE_LOCK_TYPE")

    def test_byte_integrity_does_not_claim_dependency_safety(self):
        result = verify_dependency_lock_artifact(b"same", b"same")
        self.assertFalse(result["dependency_safety_established"])
        self.assertFalse(result["dependency_graph_authenticated"])
        self.assertFalse(result["vulnerability_status_established"])
        self.assertFalse(result["reproducible_build_established"])


if __name__ == "__main__":
    unittest.main()
