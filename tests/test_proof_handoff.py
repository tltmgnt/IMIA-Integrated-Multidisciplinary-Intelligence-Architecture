import unittest
from imia.proof_handoff import build_handoff, verify_package
from imia.proof_obligations import Obligation
from imia.lemma_review import Review
from imia.semantic_alignment import Alignment
from imia.rh_ledger_evidence import SERIES_STATEMENT
from imia.unified_evidence_registry import execute, SERIES_CHECK


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.o = Obligation("o", "p", "obligation", "a" * 64)
        self.c = Review("c", "p", SERIES_STATEMENT, "node")
        self.a = Alignment("o", "c", "obligation", SERIES_STATEMENT, "a" * 64,
                           (), "scope", "justification", "reviewer", "ACCEPTED")
        self.e = execute(self.c, {"check": SERIES_CHECK, "candidate_id": "c",
                                  "k": 2, "n": 3})

    def build(self, **kwargs):
        args = dict(items=[self.o], candidates=[self.c], alignments=[self.a],
                    assumptions=[], obligation_id="o", candidate_id="c",
                    evidence_record=self.e, proof_text="Draft proof")
        args.update(kwargs)
        return build_handoff(**args)

    def test_deterministic(self):
        p = self.build(questions=("B", "A"))
        self.assertEqual(p, self.build(questions=("A", "B")))
        self.assertTrue(verify_package(p)["matches"])
        self.assertEqual(p["payload"]["proof_validity"], "NOT_ASSESSED")
        self.assertEqual(self.o.state.value, "OPEN")

    def test_tampering(self):
        p = self.build()
        p["payload"]["candidate_proof"] = "changed"
        self.assertFalse(verify_package(p)["matches"])

    def test_blocked(self):
        with self.assertRaises(ValueError):
            self.build(evidence_record=None)
        with self.assertRaises(ValueError):
            self.build(proof_text=" ")

    def test_detached(self):
        p = self.build()
        self.e["proof_validity"] = "changed"
        self.assertTrue(verify_package(p)["matches"])

    def test_bad_question(self):
        with self.assertRaises(ValueError):
            self.build(questions=("",))


if __name__ == "__main__":
    unittest.main()
