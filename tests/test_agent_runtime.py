import json
import unittest

from imia.agent_runtime import MockProvider, ROLES, parse_proposal, run_research


class RuntimeTests(unittest.TestCase):
    def test_complete(self):
        result = run_research(MockProvider(), "Test question")
        self.assertTrue(result.completed)
        self.assertEqual(tuple(p.role for p in result.proposals), ROLES)
        self.assertTrue(all(p.status == "PROPOSED" for p in result.proposals))
        self.assertTrue(json.loads(result.to_json())["completed"])

    def test_invalid_outputs(self):
        for raw in ('null', '{}', '{"statement":"", "evidence_ids":[]}',
                    '{"statement":"x","evidence_ids":["unknown"]}',
                    '{"statement":"x","evidence_ids":[],"status":"SUPPORTED"}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_proposal("research", raw, {"known"})

    def test_known_reference(self):
        p = parse_proposal("research", '{"statement":"x","evidence_ids":["known"]}', {"known"})
        self.assertEqual(p.evidence_ids, ("known",))

    def test_provider_failure_stops_run(self):
        class Failing:
            def generate(self, role, context):
                if role == "representation":
                    raise RuntimeError("failure")
                return '{"statement":"x","evidence_ids":[]}'
        result = run_research(Failing(), "Test")
        self.assertFalse(result.completed)
        self.assertEqual(len(result.proposals), 1)
        self.assertIn("representation", result.error)

    def test_empty_question(self):
        with self.assertRaises(ValueError):
            run_research(MockProvider(), " ")
