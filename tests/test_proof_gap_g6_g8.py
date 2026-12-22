import unittest
from imia.proof_gap_g6_g8 import Obligation, analyze, demo


class ProofGapTests(unittest.TestCase):
    def test_demo_is_not_proof(self):
        r = analyze(demo())
        self.assertFalse(r["theorem_established"])
        self.assertEqual(set(r["gap_summary"]), {"G6", "G7", "G8"})
        self.assertEqual(r["results"]["G6-proof"]["unresolved"],
                         ["G6-proof", "G7-domain", "G8-bridge"])

    def test_review_closure_is_not_theorem(self):
        n = Obligation("x", "G6", "identity", evidence=("review:1",),
                       review="REVIEWED", domain="integers")
        r = analyze([n])
        self.assertTrue(r["results"]["x"]["review_closure"])
        self.assertFalse(r["theorem_established"])

    def test_missing_and_cycle(self):
        a = Obligation("a", "G6", "A", requires=("b", "missing"))
        b = Obligation("b", "G7", "B", requires=("a",))
        r = analyze([a, b])["results"]["a"]
        self.assertTrue(r["cycle"])
        self.assertEqual(r["missing"], ["missing"])
        self.assertFalse(r["review_closure"])

    def test_bridge_requires_mapping(self):
        n = Obligation("x", "G8", "translation", evidence=("review:1",),
                       review="REVIEWED", domain="integers")
        self.assertIn("missing_theory_mapping", analyze([n])["results"]["x"]["local_blockers"])

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            analyze([demo()[0], demo()[0]])

    def test_rejected_evidence_blocks_descendants(self):
        a = Obligation("a", "G7", "A", evidence=("r",), review="REJECTED", domain="Z")
        b = Obligation("b", "G6", "B", requires=("a",), evidence=("s",),
                       review="REVIEWED", domain="Z")
        self.assertFalse(analyze([a,b])["results"]["b"]["review_closure"])


if __name__ == "__main__":
    unittest.main()
