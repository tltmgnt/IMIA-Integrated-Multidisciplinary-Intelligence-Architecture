import unittest
from imia.proof_obligations import Obligation
from imia.lemma_review import Review
from imia.semantic_alignment import Alignment
from imia.assumption_review import Assumption
from imia.proof_readiness import readiness
from imia.rh_ledger_evidence import SERIES_STATEMENT
from imia.unified_evidence_registry import execute, SERIES_CHECK


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.o = Obligation("o", "p", "obligation", "a" * 64)
        self.c = Review("c", "p", SERIES_STATEMENT, "node")
        self.a = Alignment("o", "c", "obligation", SERIES_STATEMENT,
                           "a" * 64, ("a",), "scope", "justification",
                           "reviewer", "ACCEPTED")
        self.assumption = Assumption("a", "assumption", evidence=("ref",),
                                     reviewer="reviewer", status="ACCEPTED")
        self.record = execute(self.c, {"check": SERIES_CHECK, "candidate_id": "c",
                                       "k": 2, "n": 3})

    def run_gate(self, **kw):
        args = dict(items=[self.o], candidates=[self.c], alignments=[self.a],
                    assumptions=[self.assumption], obligation_id="o",
                    candidate_id="c", evidence_record=self.record)
        args.update(kw)
        return readiness(**args)

    def test_ready_not_proven(self):
        report = self.run_gate()
        self.assertEqual(report["decision"], "READY_FOR_INDEPENDENT_REVIEW")
        self.assertEqual(report["proof_validity"], "NOT_ASSESSED")
        self.assertEqual(self.o.state.value, "OPEN")

    def test_missing_evidence_and_alignment(self):
        report = self.run_gate(alignments=[], evidence_record=None)
        self.assertEqual(report["blockers"], ["ALIGNMENT_NOT_ACCEPTED", "EVIDENCE_MISSING"])

    def test_pending_assumption(self):
        report = self.run_gate(assumptions=[Assumption("a", "assumption")])
        self.assertIn("ASSUMPTIONS_NOT_REVIEW_READY", report["blockers"])

    def test_replay_mismatch(self):
        changed = dict(self.record, proof_validity="CLAIMED")
        self.assertIn("EVIDENCE_REPLAY_MISMATCH", self.run_gate(evidence_record=changed)["blockers"])

    def test_counterexample(self):
        from dataclasses import replace
        c = replace(self.c, counterexamples=("witness",))
        self.assertIn("OUTSTANDING_COUNTEREXAMPLES", self.run_gate(candidates=[c])["blockers"])

    def test_unknown_identity(self):
        with self.assertRaises(ValueError):
            self.run_gate(candidate_id="unknown")

    def test_unresolved_dependency(self):
        other = Obligation("other", "p", "other", "b" * 64)
        self.o.dependencies = ("other",)
        self.assertIn("UNRESOLVED_OBLIGATION_DEPENDENCIES",
                      self.run_gate(items=[self.o, other])["blockers"])


if __name__ == "__main__":
    unittest.main()
