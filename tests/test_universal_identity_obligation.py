import unittest
from dataclasses import replace
from imia.universal_identity_obligation import (
    UniversalIdentityObligation, build_report, verify_report, THEOREM,
)


class UniversalIdentityObligationTests(unittest.TestCase):
    def setUp(self):
        self.item = UniversalIdentityObligation(
            "poly-equality", (1, 2), (1, 2), "Int", THEOREM, "forall",
            "a" * 64, ((0, 1, 1), (1, 3, 3)),
        )

    def test_report_keeps_universal_claim_unproved(self):
        report = build_report(self.item)
        p = report["payload"]
        self.assertEqual(p["quantifier"], "forall x : Int")
        self.assertTrue(p["finite_diagnostics_all_agree"])
        self.assertFalse(p["finite_diagnostics_are_proof"])
        self.assertEqual(p["formal_status"], "LEAN_REPLAY_REQUIRED")
        self.assertEqual(p["proof_validity"], "NOT_ESTABLISHED_BY_THIS_REPORT")
        self.assertTrue(verify_report(report))

    def test_disagreement_is_only_diagnostic(self):
        report = build_report(replace(self.item, finite_diagnostics=((0, 1, 9),)))
        self.assertFalse(report["payload"]["finite_diagnostics_all_agree"])
        self.assertFalse(report["payload"]["finite_diagnostics_are_proof"])

    def test_rejects_wrong_scope(self):
        for item in (
            replace(self.item, domain="Real"),
            replace(self.item, theorem_ref="other.theorem"),
            replace(self.item, quantifier="exists"),
            replace(self.item, source_sha256="bad"),
            replace(self.item, left_coefficients=(1, True)),
        ):
            with self.assertRaises(ValueError):
                build_report(item)

    def test_tampering_detected(self):
        report = build_report(self.item)
        report["payload"]["formal_status"] = "PROVED"
        self.assertFalse(verify_report(report))


if __name__ == "__main__":
    unittest.main()
