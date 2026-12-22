import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS
from imia.integrity_gate import assess_integrity_gate


class GateTests(unittest.TestCase):
    def gate(self, ready, assessments, bundles, runs, names, audit=None):
        graph = NS(review_ready=ready, assessments=assessments)
        with patch("imia.integrity_gate.assess_prover_evidence_graph", return_value=graph), \
             patch("imia.integrity_gate.assess_integrity", return_value=audit):
            return assess_integrity_gate([], "root", {}, {}, bundles, {}, {}, {}, {},
                policy=None, producer_environment=None, authenticate=None,
                runs=runs, theorem_names=names, allowed_axioms=frozenset())

    def test_empty_graph_fails(self):
        self.assertFalse(self.gate(True, [], {}, {}, {}).review_ready)

    def test_missing_run_fails(self):
        g = self.gate(True, [NS(obligation_id="a")], {"a": NS()}, {}, {"a": "t"})
        self.assertFalse(g.review_ready)
        self.assertEqual(g.audits, (("a", None),))

    def test_requires_both_graph_and_audit(self):
        args = ([NS(obligation_id="a")],
                {"a": NS(theorem=b"", candidate=b"", result=b"")},
                {"a": NS()}, {"a": "t"})
        self.assertFalse(self.gate(False, *args, NS(accepted=True)).review_ready)
        self.assertFalse(self.gate(True, *args, NS(accepted=False)).review_ready)
        g = self.gate(True, *args, NS(accepted=True))
        self.assertTrue(g.review_ready)
        self.assertEqual(g.proof_validity, "NOT_ASSESSED")
