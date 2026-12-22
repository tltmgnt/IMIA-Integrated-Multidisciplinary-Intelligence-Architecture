import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
from imia.replay_gate import assess_replay_gate


class ReplayGateTests(unittest.TestCase):
    def gate(self, ready, audits, bindings, replay):
        bundle = NS(theorem=b"t", candidate=b"c", result=b"r")
        with patch("imia.replay_gate.assess_integrity_gate",
                   return_value=NS(review_ready=ready, audits=audits)), \
             patch("imia.replay_gate.assess_replay", return_value=replay) as check:
            result = assess_replay_gate([], "root", {}, {}, {"a": bundle, "b": bundle},
                {}, {}, {}, {}, policy=None, producer_environment=None,
                authenticate=None, runs={"a": object(), "b": object()},
                theorem_names={"a": "a", "b": "b"}, allowed_axioms=frozenset(),
                reviewed_bindings=bindings, executable="lean")
            return result, check.call_count

    def test_empty(self):
        result, count = self.gate(True, [], {}, NS(accepted=True))
        self.assertFalse(result.review_ready)
        self.assertEqual(count, 0)

    def test_missing_binding(self):
        result, count = self.gate(True, [("a", NS(accepted=True)),
            ("b", NS(accepted=True))], {"a": ("a",)}, NS(accepted=True))
        self.assertFalse(result.review_ready)
        self.assertEqual(count, 1)

    def test_rejected_audit(self):
        result, count = self.gate(True, [("a", NS(accepted=False))],
                                  {"a": ("a",)}, NS(accepted=True))
        self.assertFalse(result.review_ready)
        self.assertEqual(count, 0)

    def test_replay_and_graph_required(self):
        args = ([("a", NS(accepted=True)), ("b", NS(accepted=True))],
                {"a": ("a",), "b": ("b",)})
        self.assertFalse(self.gate(False, *args, NS(accepted=True))[0].review_ready)
        self.assertFalse(self.gate(True, *args, NS(accepted=False))[0].review_ready)
        result, count = self.gate(True, *args, NS(accepted=True))
        self.assertTrue(result.review_ready)
        self.assertEqual(count, 2)
        self.assertEqual(result.proof_validity, "NOT_ASSESSED")
