import unittest

from imia.unified_mathematical_assurance import (
    evaluate_unified_mathematical_assurance,
    verify_unified_assurance_fingerprint,
)


class UnifiedAssuranceTests(unittest.TestCase):
    def evaluate(self, **overrides):
        values = {
            "claim_id": "claim-1",
            "claim_statement": "For all x in D, P(x).",
            "source_commit": "a" * 40,
            "quiver_dossier": None,
            "obligation_record": None,
            "formal_validation": None,
            "independent_review": None,
        }
        values.update(overrides)
        return evaluate_unified_mathematical_assurance(**values)

    def test_missing_snapshots_fail_closed(self):
        result = self.evaluate()
        self.assertEqual(result["disposition"], "BLOCKED")
        self.assertEqual(set(result["blockers"]), {
            "QUIVER_SNAPSHOT_MISSING", "OBLIGATIONS_SNAPSHOT_MISSING",
            "FORMAL_SNAPSHOT_MISSING", "REVIEW_SNAPSHOT_MISSING", "PROVENANCE_SNAPSHOT_MISSING",
        })

    def test_result_fingerprint_detects_mutation(self):
        result = self.evaluate()
        self.assertTrue(verify_unified_assurance_fingerprint(result))
        result["disposition"] = "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE"
        self.assertFalse(verify_unified_assurance_fingerprint(result))

    def test_non_mapping_snapshot_is_blocked(self):
        result = self.evaluate(quiver_dossier="passed")
        self.assertEqual(result["gates"]["quiver"], "INVALID")
        self.assertIn("QUIVER_SNAPSHOT_INVALID", result["blockers"])
        self.assertEqual(result["disposition"], "BLOCKED")

    def test_empty_snapshot_does_not_pass(self):
        result = self.evaluate(quiver_dossier={})
        self.assertEqual(result["disposition"], "BLOCKED")
        self.assertNotEqual(result["gates"].get("quiver"), "PASSED")


if __name__ == "__main__":
    unittest.main()
