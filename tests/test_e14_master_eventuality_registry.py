from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "e14_master_eventuality_validator",
    ROOT / "tools" / "validate_e14_master_eventuality_registry.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def load():
    registry = json.loads((ROOT / "docs/E14_MASTER_EVENTUALITY_REGISTRY.json").read_text())
    graph = json.loads((ROOT / "docs/E14_EVENT_DEPENDENCY_GRAPH.json").read_text())
    return registry, graph


class TestE14MasterEventualityRegistry(unittest.TestCase):
    def test_master_registry_has_exact_160_unique_events(self):
        registry, graph = load()
        self.assertEqual(MODULE.validate(registry, graph), [])
        self.assertEqual(len(registry["scenarios"]), 160)
        self.assertEqual(len(graph["nodes"]), 160)
        self.assertTrue(all(x["execution_status"] == "NOT_RUN" for x in registry["scenarios"]))
        self.assertTrue(all(x["implementation_status"] == "SPECIFIED_NOT_IMPLEMENTED" for x in registry["scenarios"]))

    def test_missing_event_is_rejected(self):
        registry, graph = load()
        registry["scenarios"].pop()
        self.assertTrue(any("exactly EV-001 through EV-160" in x for x in MODULE.validate(registry, graph)))

    def test_duplicate_event_is_rejected(self):
        registry, graph = load()
        registry["scenarios"][1]["id"] = registry["scenarios"][0]["id"]
        errors = MODULE.validate(registry, graph)
        self.assertTrue(any("duplicate master event IDs" in x for x in errors))

    def test_unknown_disposition_is_rejected(self):
        registry, graph = load()
        registry["scenarios"][0]["tect_x"] = "IGNORE"
        self.assertTrue(any("invalid TECT-X" in x for x in MODULE.validate(registry, graph)))

    def test_unimplemented_event_cannot_pass(self):
        registry, graph = load()
        registry["scenarios"][0]["execution_status"] = "PASS"
        self.assertTrue(any("unimplemented event cannot PASS" in x for x in MODULE.validate(registry, graph)))

    def test_dependency_graph_rejects_unknown_endpoint(self):
        registry, graph = load()
        graph["edges"].append({"from": "EV-001", "to": "EV-999", "kind": "bad"})
        self.assertTrue(any("invalid endpoint" in x for x in MODULE.validate(registry, graph)))

    def test_dependency_graph_rejects_non_string_nodes_without_crashing(self):
        registry, graph = load()
        graph["nodes"][0] = {"not": "an id"}
        errors = MODULE.validate(registry, graph)
        self.assertTrue(any("nodes must equal" in x for x in errors))

    def test_dependency_graph_rejects_non_string_edge_endpoints_without_crashing(self):
        registry, graph = load()
        graph["edges"].append({"from": {}, "to": "EV-002", "kind": "malformed"})
        errors = MODULE.validate(registry, graph)
        self.assertTrue(any("invalid endpoint" in x for x in errors))

    def test_dependency_graph_rejects_cycles(self):
        registry, graph = load()
        graph["edges"].extend([
            {"from": "EV-150", "to": "EV-151", "kind": "cycle-a"},
            {"from": "EV-151", "to": "EV-150", "kind": "cycle-b"},
        ])
        self.assertTrue(any("contains a cycle" in x for x in MODULE.validate(registry, graph)))

    def test_event_dependencies_reject_unknown_ids(self):
        registry, graph = load()
        registry["scenarios"][0]["dependencies"] = ["EV-999"]
        self.assertTrue(any("unknown EV IDs" in x for x in MODULE.validate(registry, graph)))

    def test_dependency_graph_rejects_missing_nodes(self):
        registry, graph = load()
        graph["nodes"].pop()
        self.assertTrue(any("nodes must equal" in x for x in MODULE.validate(registry, graph)))

    def test_test_mapping_cannot_escape_repository(self):
        registry, graph = load()
        registry["scenarios"][0]["test_mapping"]["path"] = "../../outside.py"
        self.assertTrue(any("escapes repository" in x for x in MODULE.validate(registry, graph)))

    def test_taxonomy_does_not_invent_canonical_event_equivalence(self):
        registry, graph = load()
        row = registry["scenarios"][0]
        row["canonical_event_id"] = "E001"
        self.assertTrue(any("cannot claim canonical linkage" in x for x in MODULE.validate(registry, graph)))

    def test_taxonomy_overlay_must_not_claim_authority(self):
        registry, graph = load()
        registry["registry_role"] = "AUTHORITATIVE"
        self.assertTrue(any("non-authoritative overlay" in x for x in MODULE.validate(registry, graph)))

    def test_policy_is_fail_closed(self):
        registry, graph = load()
        registry["policy"]["unknown_never_pass"] = False
        self.assertTrue(any("unknown_never_pass must be true" in x for x in MODULE.validate(registry, graph)))

    def test_non_object_registry_is_rejected(self):
        self.assertTrue(MODULE.validate([], {}))


if __name__ == "__main__":
    unittest.main()
