import copy
import unittest
from imia.identity_certificate import construct, check, from_discovery
from imia.discovery_workflow import run


class CertificateTests(unittest.TestCase):
    def test_identity(self):
        self.assertEqual(check(construct([1, 2, 1], [1, 2, 1]))["status"],
                         "VERIFIED_IDENTITY")

    def test_rejected(self):
        result = check(construct([1, 2], [1, 3]))
        self.assertEqual(result["status"], "REJECTED")
        self.assertEqual(result["witness"]["coefficient"], 1)

    def test_tamper(self):
        cert = copy.deepcopy(construct([1], [1]))
        cert["payload"]["rows"][0][2] = 9
        self.assertEqual(check(cert)["status"], "INVALID")

    def test_malformed(self):
        self.assertEqual(check({})["status"], "INVALID")

    def test_discovery(self):
        report = run([1, 2, 1])
        candidate = report["payload"]["exact_matches"][0]
        result = from_discovery(report, candidate)
        self.assertEqual(result["review_state"], "PENDING")
        self.assertFalse(result["millennium_solution"])
        with self.assertRaises(ValueError):
            from_discovery(report, [99])
        report["payload"]["lhs"] = [99]
        with self.assertRaises(ValueError):
            from_discovery(report, candidate)


if __name__ == "__main__":
    unittest.main()
