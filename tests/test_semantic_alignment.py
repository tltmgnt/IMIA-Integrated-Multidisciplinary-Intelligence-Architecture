import unittest
from dataclasses import replace
from imia.proof_obligations import Obligation, State
from imia.lemma_review import Review
from imia.semantic_alignment import Alignment, assess


class AlignmentTests(unittest.TestCase):
    def setUp(self):
        self.o = Obligation("o", "p", "Target", "a"*64)
        self.c = Review("c", "p", "Candidate", "root")
        self.a = Alignment("o", "c", "Target", "Candidate", "a"*64,
                           ("Assumption",), "Finite scope", "Proposed argument")

    def test_pending_and_accepted_are_not_proofs(self):
        for a in (self.a, replace(self.a, review_status="ACCEPTED", reviewer="reviewer")):
            result = assess([self.o], [self.c], [a])
            self.assertEqual(result["proof_validity"], "NOT_ASSESSED")
            self.assertEqual(result["alignments"][0]["obligation_state"], "OPEN")
            self.assertEqual(self.o.state, State.OPEN)

    def test_stale_bindings(self):
        for a in (replace(self.a, source_sha256="b"*64),
                  replace(self.a, candidate_statement="Changed"),
                  replace(self.a, obligation_statement="Changed")):
            with self.assertRaises(ValueError):
                assess([self.o], [self.c], [a])

    def test_invalid_review_and_scope(self):
        for a in (replace(self.a, review_status="ACCEPTED"),
                  replace(self.a, scope=""), replace(self.a, assumptions=("",)),
                  replace(self.a, review_status="VERIFIED")):
            with self.assertRaises(ValueError):
                assess([self.o], [self.c], [a])

    def test_duplicate_and_unknown(self):
        for entries in ([self.a, self.a], [replace(self.a, candidate_id="missing")]):
            with self.assertRaises(ValueError):
                assess([self.o], [self.c], entries)
        with self.assertRaises(ValueError):
            assess([self.o], [replace(self.c, problem_id="other")], [self.a])
