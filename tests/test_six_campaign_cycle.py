import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from imia.six_campaign_cycle import IDS, digest, probe, run_cycle, write_cycle


class CycleTests(unittest.TestCase):
    def test_probes(self):
        for pid in IDS:
            with self.subTest(pid=pid):
                result = probe(pid)
                self.assertTrue(result["check"])
                self.assertEqual(result, probe(pid))
        with self.assertRaises(ValueError):
            probe("unknown")

    def test_cycle_and_manifest(self):
        report = run_cycle()
        self.assertEqual([c["problem_id"] for c in report["campaigns"]], list(IDS))
        self.assertFalse(report["solution_claim"])
        self.assertTrue(report["workflow_replay"]["reproduced"])
        self.assertTrue(all(c["assurance"] == "BLOCKED" for c in report["campaigns"]))
        payload = dict(report)
        self.assertEqual(payload.pop("digest"), digest(payload))
        with tempfile.TemporaryDirectory() as tmp:
            root = write_cycle(report, tmp)
            manifest = json.loads((root / "manifest.json").read_text())
            expected_names = {"results.json", "cross-problem.json", "campaign-pipeline-dashboard.json"} | {
                problem_id + ".json" for problem_id in IDS
            }
            self.assertEqual(set(manifest), expected_names)
            dashboard = report["campaign_pipeline_dashboard"]
            self.assertEqual(
                json.loads((root / "campaign-pipeline-dashboard.json").read_text()),
                dashboard,
            )
            self.assertEqual(dashboard["campaigns_total"], len(IDS))
            self.assertEqual(dashboard["smoke_tests"], len(IDS))
            self.assertEqual(dashboard["independent_reproductions"], 0)
            self.assertEqual(dashboard["assurance"], "BLOCKED")
            for name, expected in manifest.items():
                self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), expected)
            with self.assertRaises(FileExistsError):
                write_cycle(report, tmp)

    def test_unique_runs(self):
        self.assertNotEqual(run_cycle()["run_id"], run_cycle()["run_id"])
