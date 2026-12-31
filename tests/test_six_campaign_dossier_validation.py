"""Adversarial regression tests for six-campaign dossier validation."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from imia.six_campaign_cycle import run_cycle, write_cycle
from scripts.validate_six_campaign_dossiers import validate_campaign_run


class SixCampaignDossierValidationTests(unittest.TestCase):
    def _run(self, directory: str) -> Path:
        return write_cycle(run_cycle(), directory)

    def test_valid_six_campaign_run_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            result = validate_campaign_run(root)
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            self.assertNotIn("manifest.json", manifest)
            self.assertEqual(set(manifest), {
                path.name for path in root.glob("*.json") if path.name != "manifest.json"
            })
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["campaign_count"], 6)
        self.assertEqual(result["dossier_count"], 6)
        self.assertIs(result["solution_claim"], False)
        self.assertEqual(result["assurance"], "BLOCKED")

    def test_output_parent_resolves_single_immutable_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp)
            result = validate_campaign_run(tmp)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["campaign_count"], 6)

    def test_output_parent_rejects_ambiguous_multiple_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            shutil.copytree(root, Path(tmp) / "second-run")
            with self.assertRaisesRegex(ValueError, "exactly one campaign run"):
                validate_campaign_run(tmp)

    def test_missing_campaign_dossier_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            (root / "navier-stokes.json").unlink()
            with self.assertRaisesRegex(ValueError, "dossier missing"):
                validate_campaign_run(root)

    def test_tampered_dossier_is_rejected_by_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            path = root / "manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["navier-stokes.json"] = "0" * 64
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                validate_campaign_run(root)

    def test_manifest_self_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            path = root / "manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["manifest.json"] = "0" * 64
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid artifact name"):
                validate_campaign_run(root)

    def test_manifest_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            path = root / "manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["../outside.json"] = "0" * 64
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid artifact name"):
                validate_campaign_run(root)

    def test_unsupported_claim_promotion_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._run(tmp)
            result_path = root / "results.json"
            report = json.loads(result_path.read_text(encoding="utf-8"))
            report["campaigns"][0]["solution_claim"] = True
            result_path.write_text(json.dumps(report), encoding="utf-8")
            dossier = root / "riemann-hypothesis.json"
            dossier_data = json.loads(dossier.read_text(encoding="utf-8"))
            dossier_data["solution_claim"] = True
            dossier.write_text(json.dumps(dossier_data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported evidence promotion"):
                validate_campaign_run(root)


if __name__ == "__main__":
    unittest.main()
