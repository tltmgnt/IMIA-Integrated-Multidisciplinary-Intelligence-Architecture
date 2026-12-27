from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from imia.three_language_assurance import (
    AssuranceVerificationError,
    verify_manifest,
)


class ThreeLanguageAssuranceAdapterTests(unittest.TestCase):
    def test_returns_rust_verified_receipt(self):
        completed = type(
            "Completed",
            (),
            {
                "returncode": 0,
                "stdout": json.dumps(
                    {"schema": "imia.three_language_assurance.v1", "valid": True}
                ),
                "stderr": "",
            },
        )()
        with patch(
            "imia.three_language_assurance.subprocess.run", return_value=completed
        ) as run:
            result = verify_manifest("manifest.json", "rust-verifier")
        self.assertTrue(result["valid"])
        self.assertEqual(run.call_args.args[0], ("rust-verifier", "manifest.json"))

    def test_rejects_failed_rust_verification(self):
        completed = type(
            "Completed",
            (),
            {
                "returncode": 2,
                "stdout": "",
                "stderr": "formal claim requires KERNEL_CHECKED Lean evidence",
            },
        )()
        with (
            patch(
                "imia.three_language_assurance.subprocess.run",
                return_value=completed,
            ),
            self.assertRaisesRegex(AssuranceVerificationError, "KERNEL_CHECKED"),
        ):
            verify_manifest("manifest.json", "rust-verifier")

    def test_rejects_malformed_receipt(self):
        completed = type(
            "Completed", (), {"returncode": 0, "stdout": "not-json", "stderr": ""}
        )()
        with (
            patch(
                "imia.three_language_assurance.subprocess.run",
                return_value=completed,
            ),
            self.assertRaisesRegex(AssuranceVerificationError, "invalid JSON"),
        ):
            verify_manifest("manifest.json", "rust-verifier")

    def test_rejects_receipt_without_valid_true(self):
        completed = type(
            "Completed",
            (),
            {
                "returncode": 0,
                "stdout": json.dumps(
                    {"schema": "imia.three_language_assurance.v1", "valid": False}
                ),
                "stderr": "",
            },
        )()
        with (
            patch(
                "imia.three_language_assurance.subprocess.run",
                return_value=completed,
            ),
            self.assertRaisesRegex(
                AssuranceVerificationError, "invalid assurance receipt"
            ),
        ):
            verify_manifest("manifest.json", "rust-verifier")


if __name__ == "__main__":
    unittest.main()
