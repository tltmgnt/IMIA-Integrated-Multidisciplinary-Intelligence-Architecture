"""Synthetic tests for longitudinal research memory."""
import unittest
from dataclasses import replace

from imia.longitudinal_research_memory import (
    ZERO_DIGEST, append_research_event, assess_research_memory,
    create_research_memory, query_research_timeline,
    validate_research_memory, validate_research_memory_assessment,
)

D = "a" * 64
S = "b" * 64
SRC = "c" * 64
MANIFEST = "d" * 64


class LongitudinalResearchMemoryTests(unittest.TestCase):
    def setUp(self):
        self.ledger = create_research_memory("ledger-1")

    def add(self, ledger=None, **overrides):
        values = dict(
            event_id="e1", event_type="HYPOTHESIS_PROPOSED",
            problem_id="riemann", statement_id="RH-v1",
            statement_version=1, statement_sha256=S, source_sha256=SRC,
            candidate_id="candidate-1", research_track="analytic",
            description="Initial hypothesis",
        )
        values.update(overrides)
        return append_research_event(ledger or self.ledger, **values)

    def test_create_empty_ledger(self):
        validate_research_memory(self.ledger)
        self.assertEqual(self.ledger.events, ())

    def test_append_creates_hash_chained_event(self):
        ledger = self.add()
        self.assertEqual(ledger.events[0].previous_event_sha256, ZERO_DIGEST)
        validate_research_memory(ledger)

    def test_append_parent_and_supersession(self):
        first = self.add()
        second = self.add(first, event_id="e2", event_type="HYPOTHESIS_UPDATED",
                          description="Revised hypothesis",
                          parent_event_ids=("e1",), supersedes_event_id="e1")
        validate_research_memory(second)
        self.assertEqual(second.events[1].sequence, 2)

    def test_unknown_parent_rejected(self):
        with self.assertRaises(ValueError):
            self.add(parent_event_ids=("missing",))

    def test_duplicate_event_id_rejected(self):
        first = self.add()
        with self.assertRaises(ValueError):
            self.add(first, parent_event_ids=("e1",))

    def test_broken_chain_rejected(self):
        ledger = self.add()
        event = replace(ledger.events[0], previous_event_sha256=D)
        tampered = replace(ledger, events=(event,))
        with self.assertRaises(ValueError):
            validate_research_memory(tampered)

    def test_event_digest_tampering_rejected(self):
        ledger = self.add()
        event = replace(ledger.events[0], description="tampered")
        tampered = replace(ledger, events=(event,))
        with self.assertRaises(ValueError):
            validate_research_memory(tampered)

    def test_reproduction_requires_manifest(self):
        with self.assertRaises(ValueError):
            self.add(event_type="REPRODUCTION_RECORDED")

    def test_reproduction_manifest_is_bound(self):
        ledger = self.add(event_type="REPRODUCTION_RECORDED",
                          reproducibility_manifest_sha256=MANIFEST)
        validate_research_memory(ledger)

    def test_stale_statement_and_source_are_detected(self):
        ledger = self.add()
        report = assess_research_memory(ledger, {"RH-v1": (2, D, D)})
        self.assertEqual(report.stale_event_ids, ("e1",))
        validate_research_memory_assessment(report)

    def test_exact_binding_is_current(self):
        ledger = self.add()
        report = assess_research_memory(ledger, {"RH-v1": (1, S, SRC)})
        self.assertEqual(report.current_event_ids, ("e1",))
        self.assertEqual(report.stale_event_ids, ())

    def test_timeline_filters(self):
        first = self.add()
        second = self.add(first, event_id="e2", event_type="EXPERIMENT_RECORDED",
                          parent_event_ids=("e1",), description="Run recorded")
        timeline = query_research_timeline(second, event_types=("EXPERIMENT_RECORDED",))
        self.assertEqual(tuple(x.event_id for x in timeline.events), ("e2",))

    def test_statement_version_must_be_positive(self):
        with self.assertRaises(ValueError):
            self.add(statement_version=0)


if __name__ == "__main__":
    unittest.main()
