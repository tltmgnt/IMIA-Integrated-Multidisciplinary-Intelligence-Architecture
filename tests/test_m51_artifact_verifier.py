"""Tests for both generated-cycle and open-ended evidence-bundle manifests."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.m51_verify_artifacts import verify_evidence_bundle


class EvidenceBundleVerifierTests(unittest.TestCase):
    def test_open_ended_six_campaign_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dossiers = [
                "riemann-hypothesis.md", "navier-stokes.md", "yang-mills.md",
                "hodge.md", "bsd.md", "p-vs-np.md",
            ]
            for name in dossiers + [
                "README.md", "cross-problem-discovery.md",
                "unresolved-obligations.md",
            ]:
                (root / name).write_text("reviewable dossier\n")
            cycle_id = "test-open-cycle"
            status = "INITIAL_CLAIM_AUDIT_IN_PROGRESS"
            (root / "evidence-manifest.json").write_text(json.dumps({
                "schema": "imia.evidence-manifest.v1",
                "cycle_id": cycle_id,
                "status": status,
                "source_commit": "a" * 40,
                "campaign_dossiers": dossiers,
                "execution_audit": {"path": "execution-audit.json"},
            }))
            (root / "execution-audit.json").write_text(json.dumps({
                "schema": "imia.open-ended-cycle-execution-audit.v1",
                "counts": {"campaigns_total": 6},
                "assurance": "BLOCKED_MISSING_PROVENANCE",
                "solution_claim": False,
                "proof_claim": False,
            }))
            (root / "results.json").write_text(json.dumps({
                "cycle_id": cycle_id,
                "status": status,
                "targets_solved": [],
                "campaigns": [{"id": name} for name in range(6)],
            }))
            verify_evidence_bundle(root)

    def test_rejects_missing_campaign_dossier(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "evidence-manifest.json").write_text(json.dumps({
                "schema": "imia.evidence-manifest.v1",
                "cycle_id": "test",
                "status": "INITIAL_CLAIM_AUDIT_IN_PROGRESS",
                "source_commit": "a" * 40,
                "campaign_dossiers": [],
            }))
            with self.assertRaises(ValueError):
                verify_evidence_bundle(root)


if __name__ == "__main__":
    unittest.main()
