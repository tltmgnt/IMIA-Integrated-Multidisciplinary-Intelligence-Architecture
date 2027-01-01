from __future__ import annotations

import unittest

from imia.uem_scenario_engine import UEMSearchLedger, generate_region
from imia.uem_tga_adapter import to_tga_topology_state
from imia.tga_omega import TopologyState


class UEMTGAAdapterTests(unittest.TestCase):
    def test_projects_regions_candidates_status_and_evidence(self):
        region, candidates = generate_region({"domain": ["U28"], "failure": ["F25"]},
                                             max_candidates=1)
        ledger = UEMSearchLedger()
        ledger.add_region(region, candidates)
        ledger.record_outcome(candidates[0]["candidate_id"], "SEARCHED",
                              outcome="enumeration test executed",
                              evidence_refs=["artifact:sha256:abc"])
        state = to_tga_topology_state(ledger)
        self.assertIsInstance(state, TopologyState)
        self.assertEqual(len(state.nodes), 2)
        self.assertEqual(len(state.edges), 1)
        candidate_node = f"uem-candidate:{candidates[0]['candidate_id']}"
        self.assertEqual(state.constraints[f"{candidate_node}:status"], "SEARCHED")
        self.assertIn("artifact:sha256:abc", state.evidence[f"{candidate_node}:references"])

    def test_partial_region_is_visible_as_tga_constraint(self):
        region, candidates = generate_region({"a": ["1", "2", "3"]}, max_candidates=1)
        ledger = UEMSearchLedger()
        ledger.add_region(region, candidates)
        state = to_tga_topology_state(ledger)
        region_node = f"uem-region:{region['region_id']}"
        self.assertEqual(state.constraints[f"{region_node}:enumeration"], "PARTIAL")
        self.assertEqual(state.constraints[f"{region_node}:unenumerated"], "2")

    def test_rejects_non_ledger_input(self):
        with self.assertRaises(TypeError):
            to_tga_topology_state({})


if __name__ == "__main__":
    unittest.main()
