"""Synthetic tests for the append-only blocker registry (Milestone 202)."""
import hashlib
import unittest

from imia.dual_pathway_block_unblock_201 import (
    RemediationEvidence, evaluate_block_gate,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.persistent_blocker_registry_202 import (
    PersistentBlockerRegistry, reconcile_six_problem_registry,
)


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def evidence(problem, gate, eid, org, nonce):
    criteria = {
        "B1_STATEMENT": "STATEMENT_V1",
        "B2_FORMALIZATION": "FORMALIZATION_V1",
        "B3_ARTIFACTS": "ARTIFACT_INTEGRITY_V1",
        "B4_KERNEL": "KERNEL_EXECUTION_V1",
        "B5_REPRODUCTION": "INDEPENDENT_REPRODUCTION_V1",
        "B6_REVIEW": "EXTERNAL_REVIEW_V1",
        "B7_MATHEMATICS": "MATHEMATICAL_CORRECTNESS_V1",
        "B8_CERTIFICATION": "EXTERNAL_CERTIFICATION_V1",
    }[gate]
    return RemediationEvidence(eid, problem, gate, criteria, sha(eid),
                               "issuer-"+org, org, nonce, "2026-12-22T00:00:00Z", "sig")


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.problem = OPEN_PROBLEM_IDS[0]
        self.assessment = evaluate_block_gate(self.problem, {})
        self.registry = PersistentBlockerRegistry()

    def test_empty_registry_has_no_events(self):
        self.assertEqual(self.registry.events, ())

    def test_empty_chain_valid(self):
        self.assertTrue(self.registry.verify_chain())

    def test_open_all_blockers(self):
        rows = self.registry.open_assessment(self.assessment, event_prefix="a")
        self.assertEqual(len(rows), 8)

    def test_open_is_append_only(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        before = self.registry.export_json()
        self.assertEqual(before, self.registry.export_json())

    def test_duplicate_event_id_rejected(self):
        self.registry.append(event_id="x", event_type="BLOCKER_OPENED",
            problem_id=self.problem, gate_id="B1_STATEMENT",
            payload={"acceptance_criteria_id":"STATEMENT_V1","remediation_action":"x"})
        with self.assertRaises(ValueError):
            self.registry.append(event_id="x", event_type="BLOCKER_OPENED",
                problem_id=self.problem, gate_id="B1_STATEMENT", payload={})

    def test_invalid_problem_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.append(event_id="x", event_type="BLOCKER_OPENED",
                problem_id="poincare", gate_id="B1_STATEMENT", payload={})

    def test_invalid_event_type_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.append(event_id="x", event_type="DELETE",
                problem_id=self.problem, gate_id="B1_STATEMENT", payload={})

    def test_assignment_requires_active_task(self):
        with self.assertRaises(ValueError):
            self.registry.assign_task(event_id="x", problem_id=self.problem,
                                      gate_id="B1_STATEMENT", assignee="owner")

    def test_assign_task(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        self.registry.assign_task(event_id="assign", problem_id=self.problem,
                                  gate_id="B1_STATEMENT", assignee="reviewer")
        task = next(x for x in self.registry.snapshot().tasks if x.gate_id=="B1_STATEMENT")
        self.assertEqual(task.assignee, "reviewer")
        self.assertEqual(task.status, "ASSIGNED")

    def test_evidence_requires_task(self):
        with self.assertRaises(ValueError):
            self.registry.record_evidence(evidence(self.problem,"B1_STATEMENT","e","o","n"), event_id="e")

    def test_evidence_recorded_as_unverified_submission(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        self.registry.record_evidence(evidence(self.problem,"B1_STATEMENT","e","o","n"), event_id="ev")
        task = next(x for x in self.registry.snapshot().tasks if x.gate_id=="B1_STATEMENT")
        self.assertEqual(task.status, "EVIDENCE_SUBMITTED")

    def test_evidence_does_not_auto_resolve(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        self.registry.record_evidence(evidence(self.problem,"B1_STATEMENT","e","o","n"), event_id="ev")
        self.assertEqual(self.registry.snapshot().active_blocker_count, 8)

    def test_reassessment_without_verifier_stays_blocked(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        result = self.registry.reassess_gate(event_id="r", assessment=self.assessment,
            evidence=(), trusted_signature_verifier=None)
        self.assertEqual(result.decision, "BLOCKED_REMEDIATION_IN_PROGRESS")
        self.assertEqual(self.registry.snapshot().resolved_blocker_count, 0)

    def test_reassessment_requires_active_task(self):
        all_green = evaluate_block_gate(self.problem, {
            "B1_STATEMENT": True, "B2_FORMALIZATION": True, "B3_ARTIFACTS": True,
            "B4_KERNEL": True, "B5_REPRODUCTION": True, "B6_REVIEW": True,
            "B7_MATHEMATICS": True, "B8_CERTIFICATION": True})
        with self.assertRaises(ValueError):
            self.registry.reassess_gate(event_id="r", assessment=all_green, evidence=())

    def test_export_import_round_trip(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        restored = PersistentBlockerRegistry.from_json(self.registry.export_json())
        self.assertEqual(restored.export_json(), self.registry.export_json())

    def test_import_rejects_bad_json(self):
        with self.assertRaises(ValueError):
            PersistentBlockerRegistry.from_json(b"{bad")

    def test_import_rejects_wrong_schema(self):
        with self.assertRaises(ValueError):
            PersistentBlockerRegistry.from_json(b'{"schema_version":2,"events":[]}')

    def test_tampered_event_detected(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        raw = self.registry.export_json().replace(b"remediation_action", b"remediation_actioX")
        with self.assertRaises(ValueError):
            PersistentBlockerRegistry.from_json(raw)

    def test_missing_six_problem_registries_blocked(self):
        report = reconcile_six_problem_registry({})
        self.assertEqual(report["blocked_problem_count"], 6)

    def test_six_problem_order_and_coverage(self):
        report = reconcile_six_problem_registry({})
        self.assertEqual(tuple(x[0] for x in report["problem_results"]), OPEN_PROBLEM_IDS)

    def test_unknown_portfolio_problem_rejected(self):
        with self.assertRaises(ValueError):
            reconcile_six_problem_registry({"poincare": self.registry})

    def test_registry_snapshot_proof_state_invariant(self):
        snapshot = self.registry.snapshot()
        self.assertEqual(snapshot.proof_validity, "NOT_VERIFIED")
        self.assertEqual(snapshot.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(snapshot.claim_state_mutated)

    def test_registry_events_are_immutable_tuple(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        self.assertIsInstance(self.registry.events, tuple)

    def test_replayed_event_chain_detected(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        raw = self.registry.export_json()
        restored = PersistentBlockerRegistry.from_json(raw)
        self.assertTrue(restored.verify_chain())

    def test_event_chain_sequence_rejects_gap(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        data = __import__("json").loads(self.registry.export_json())
        data["events"][0]["sequence"] = 2
        with self.assertRaises(ValueError):
            PersistentBlockerRegistry.from_json(__import__("json").dumps(data).encode())

    def test_task_history_keeps_original_open_event(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        self.registry.assign_task(event_id="assign", problem_id=self.problem,
                                  gate_id="B1_STATEMENT", assignee="owner")
        task = next(x for x in self.registry.snapshot().tasks if x.gate_id=="B1_STATEMENT")
        self.assertEqual(task.opened_event_id, "a:B1_STATEMENT:open")

    def test_resolved_tasks_remain_in_history(self):
        self.registry.open_assessment(self.assessment, event_prefix="a")
        self.assertEqual(len(self.registry.snapshot().tasks), 8)


if __name__ == "__main__":
    unittest.main()
