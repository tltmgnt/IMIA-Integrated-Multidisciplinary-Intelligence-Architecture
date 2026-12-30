import json
import tempfile
import unittest

from imia.agent_network import SPECIALISTS, run_agent_network
from imia.agent_run_journal import AgentRunJournal
from imia.tect_controller import Controller


class DeterministicProvider:
    def __init__(self):
        self.calls = []

    def generate(self, role, context):
        self.calls.append((role, context))
        return json.dumps({
            "statement": f"{role} proposal for {context['question']}",
            "evidence_ids": [],
        })


class AgentNetworkTests(unittest.TestCase):
    def test_runs_all_eight_specialists_in_order(self):
        provider = DeterministicProvider()
        result = run_agent_network(provider, "Assess model X", "run-1")
        self.assertTrue(result.completed)
        self.assertEqual([p.role for p in result.proposals],
                         [agent.role for agent in SPECIALISTS])
        self.assertEqual([call[0] for call in provider.calls],
                         [agent.role for agent in SPECIALISTS])
        self.assertEqual(provider.calls[-1][1]["prior_proposals"],
                         [p.__dict__ for p in result.proposals[:-1]])
        self.assertEqual(result.governance_state, "PROPOSED_ONLY")
        self.assertEqual(len(result.controller.history()), 8)
        self.assertEqual(result.controller.claim(result.claim_ids[0])["status"], "proposed")
        self.assertEqual(len(json.loads(result.to_json())["tect_events"]), 8)

    def test_persists_successful_run_and_partial_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = AgentRunJournal(f"{directory}/runs.jsonl")
            successful = run_agent_network(
                DeterministicProvider(), "Question", "journal-run-1",
                journal=journal,
            )
            self.assertTrue(successful.completed)
            self.assertEqual(journal.get("journal-run-1")["completed"], True)
            self.assertEqual(
                len(journal.get("journal-run-1")["tect_events"]), 8
            )

            class FailingProvider(DeterministicProvider):
                def generate(self, role, context):
                    if role == "chemistry":
                        raise RuntimeError("provider failed")
                    return super().generate(role, context)

            partial = run_agent_network(
                FailingProvider(), "Question", "journal-run-2",
                journal=journal,
            )
            self.assertFalse(partial.completed)
            stored = journal.get("journal-run-2")
            self.assertEqual(stored["error"], "chemistry: RuntimeError")
            self.assertEqual(len(stored["tect_events"]), 3)
            self.assertEqual(len(journal.read_all()), 2)

    def test_journal_failure_fails_closed_without_losing_proposals(self):
        class BrokenJournal:
            def append(self, payload):
                raise OSError("storage unavailable")

        result = run_agent_network(
            DeterministicProvider(), "Question", "journal-failure",
            journal=BrokenJournal(),
        )
        self.assertFalse(result.completed)
        self.assertEqual(len(result.proposals), 8)
        self.assertEqual(len(result.controller.history()), 8)
        self.assertEqual(result.error, "journal: OSError")

    def test_registers_claims_as_proposed_only(self):
        provider = DeterministicProvider()
        controller = Controller()
        result = run_agent_network(provider, "Question", "run-2",
                                   controller=controller)
        self.assertTrue(result.completed)
        self.assertEqual(len(result.claim_ids), 8)
        for claim_id in result.claim_ids:
            self.assertEqual(controller.claim(claim_id)["status"], "proposed")
        self.assertEqual(len(controller.history()), 8)

    def test_provider_failure_preserves_partial_proposals(self):
        class FailingProvider(DeterministicProvider):
            def generate(self, role, context):
                if role == "chemistry":
                    raise RuntimeError("secret detail must not leak")
                return super().generate(role, context)

        result = run_agent_network(FailingProvider(), "Question", "run-3")
        self.assertFalse(result.completed)
        self.assertEqual([p.role for p in result.proposals],
                         ["mathematics", "physics", "biology"])
        self.assertEqual(result.error, "chemistry: RuntimeError")
        self.assertEqual(result.governance_state, "PROPOSED_ONLY")
        self.assertEqual(len(result.controller.history()), 3)
        self.assertEqual(
            [event.claim_id for event in result.controller.history()],
            ["run-3:mathematics", "run-3:physics", "run-3:biology"],
        )

    def test_invalid_or_unknown_evidence_is_rejected(self):
        class InvalidProvider(DeterministicProvider):
            def generate(self, role, context):
                return json.dumps({"statement": "claim", "evidence_ids": ["unknown"]})

        result = run_agent_network(InvalidProvider(), "Question", "run-4",
                                   evidence_ids=("known",))
        self.assertFalse(result.completed)
        self.assertEqual(result.proposals, ())
        self.assertIn("mathematics", result.error)

    def test_invalid_request_is_rejected(self):
        with self.assertRaises(ValueError):
            run_agent_network(DeterministicProvider(), " ", "run-5")
        with self.assertRaises(ValueError):
            run_agent_network(DeterministicProvider(), "Question", "run-6",
                              evidence_ids=("same", "same"))

    def test_controller_collision_fails_closed(self):
        controller = Controller()
        controller.propose("run-7:mathematics", "existing", "human")
        result = run_agent_network(DeterministicProvider(), "Question", "run-7",
                                   controller=controller)
        self.assertFalse(result.completed)
        self.assertEqual(result.proposals[0].role, "mathematics")
        self.assertEqual(result.claim_ids, ())
        self.assertIn("mathematics", result.error)


if __name__ == "__main__":
    unittest.main()
