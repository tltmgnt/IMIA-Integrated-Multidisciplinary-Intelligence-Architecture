import copy
import unittest
from imia.identity_certificate import construct
from imia.lean_identity import export, validate_export


class LeanIdentityTests(unittest.TestCase):
    def test_export(self):
        cert = construct([1, -2, 1], [1, -2, 1])
        artifact = export(cert)
        self.assertTrue(validate_export(cert, artifact))
        self.assertEqual(artifact["formal_status"], "PENDING_EXTERNAL_CHECK")
        self.assertIn("List Int", artifact["payload"]["source"])
        self.assertIn("by decide", artifact["payload"]["source"])
        self.assertFalse(artifact["millennium_solution"])

    def test_tampering(self):
        cert = construct([1], [1])
        artifact = copy.deepcopy(export(cert))
        artifact["payload"]["source"] = "axiom fake : False"
        self.assertFalse(validate_export(cert, artifact))

    def test_reject_mismatch(self):
        with self.assertRaises(ValueError):
            export(construct([1], [2]))

    def test_budget(self):
        with self.assertRaises(ValueError):
            export(construct([10**10], [10**10]))


if __name__ == "__main__":
    unittest.main()
