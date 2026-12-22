import unittest
from imia.lemma_candidates import generate_candidates, evaluate_candidate


class TestCandidates(unittest.TestCase):
    def setUp(self):
        self.spec = {"problem_id": "p", "source_sha256": "a" * 64,
                     "status": "DRAFT", "lemmas": ["Example statement"]}
        self.graph = {"problem_id": "p", "source_sha256": "a" * 64,
                      "status": "DRAFT", "root": "n", "nodes": [{"id": "n"}]}

    def test_deterministic(self):
        a = generate_candidates([self.spec], [self.graph])
        self.assertEqual(a, generate_candidates([self.spec], [self.graph]))
        self.assertEqual(a[0].status, "PROPOSED")
        self.assertEqual(evaluate_candidate(a[0])["proof_validity"], "NOT_ASSESSED")

    def test_empty(self):
        self.spec["lemmas"] = []
        self.assertEqual(generate_candidates([self.spec], [self.graph]), [])

    def test_mismatch(self):
        self.spec["source_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])

    def test_duplicate(self):
        self.spec["lemmas"] *= 2
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])

    def test_unknown_problem(self):
        self.spec["problem_id"] = "other"
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])

    def test_invalid_status(self):
        self.spec["status"] = "PROVED"
        with self.assertRaises(ValueError):
            generate_candidates([self.spec], [self.graph])


from imia.proof_obligations import Obligation, State
from imia.proof_decomposition import Decomposition
from imia.investigation_priority import Estimate
from imia.lemma_candidates import generate_obligation_lemmas


def obligation(key, statement=None, deps=()):
    return Obligation(key, "problem", statement or f"Statement for {key}",
                      "a" * 64, deps)


class TestObligationLemmaCandidates(unittest.TestCase):
    def test_candidates_preserve_statement_digest_and_assumptions(self):
        items = [obligation("T", deps=("A",)), obligation("A", "Exact lemma A"),
                 obligation("B", "Exact lemma B")]
        before = [(x.state, list(x.evidence)) for x in items]
        report = generate_obligation_lemmas(
            items, "T", (Decomposition("T", ("A", "B"), ("H",)),),
            {"T": Estimate(1, 3, 1)},
        )
        self.assertEqual([c.lemma_obligation for c in report.candidates], ["A", "B"])
        self.assertEqual(report.candidates[0].statement, "Exact lemma A")
        self.assertEqual(report.candidates[0].source_sha256, "a" * 64)
        self.assertEqual(report.candidates[0].assumptions, ("H",))
        self.assertEqual(report.unresolved_assumptions, ("H",))
        self.assertEqual(report.status, "CANDIDATE_ONLY")
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")
        self.assertEqual(before, [(x.state, list(x.evidence)) for x in items])

    def test_unregistered_child_and_unrelated_proposal(self):
        items = [obligation("T"), obligation("A")]
        report = generate_obligation_lemmas(items, "T", (
            Decomposition("T", ("A", "missing")),
            Decomposition("elsewhere", ("ghost",)),
        ))
        self.assertEqual([c.lemma_obligation for c in report.candidates], ["A"])
        self.assertEqual(report.excluded_unregistered, ("missing",))
        self.assertEqual(report.unestimated_parents, ("T",))

    def test_cycle_is_reported_without_promotion(self):
        items = [obligation("T"), obligation("A")]
        report = generate_obligation_lemmas(items, "T", (
            Decomposition("T", ("A",)), Decomposition("A", ("T",)),
        ))
        self.assertEqual(report.cycles, (("T", "A", "T"),))
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")

    def test_invalid_root_estimate_and_epsilon(self):
        items = [obligation("T"), obligation("X")]
        with self.assertRaises(ValueError):
            generate_obligation_lemmas(items, "missing", ())
        with self.assertRaises(ValueError):
            generate_obligation_lemmas(items, "T", (), {"X": Estimate(1, 1, 1)})
        with self.assertRaises(ValueError):
            generate_obligation_lemmas(items, "T", (), epsilon=0)
