import unittest
from imia.identity_certificate import construct
from imia.generalization_gap_report import report


class GeneralizationGapReportTests(unittest.TestCase):
    def test_report_preserves_open_obligations(self):
        r = report(construct([1, 2, 1], [1, 2, 1]))
        self.assertFalse(r["theorem_established"])
        self.assertTrue(r["formal_review_required"])
        self.assertEqual(r["gap_analysis"]["results"]["proof"]["unresolved"],
                         ["domain", "proof", "translation"])

    def test_rejects_unequal(self):
        with self.assertRaises(ValueError):
            report(construct([1], [2]))
