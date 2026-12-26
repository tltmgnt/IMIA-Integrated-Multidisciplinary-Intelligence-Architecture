from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry
from imia.registry_snapshot_store import (
    PersistentRegistryAdapter,
    RegistrySnapshotError,
    SnapshotConcurrencyError,
)


class PersistentRegistryAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.proof = ProofRegistry(claims=[
            Claim("claim-rh", "Exact registered RH target", "UNDER_REVIEW",
                  evidence_ids=("ev-1",), provenance=("source:campaign",))
        ])
        self.evidence = CampaignEvidenceRegistry(self.proof)
        self.evidence.register_evidence(EvidenceRecord.now(
            evidence_id="ev-1", source_id="rh-campaign",
            locator="https://example.invalid/evidence",
            evidence_type="formalization", method="pinned_ingestion",
            description="Pinned formalization source",
        ))
        self.database = Path(self.temp.name) / "registry-snapshots.sqlite"
        self.adapter = PersistentRegistryAdapter(self.database, self.proof, self.evidence)

    def test_round_trip_restores_both_registries_in_place(self):
        gateway_proof_ref = self.proof
        gateway_evidence_ref = self.evidence
        saved = self.adapter.save(expected_version=0)

        self.proof.claims = []
        self.evidence.evidence.clear()
        restored = self.adapter.restore()

        self.assertEqual(restored["version"], saved["version"])
        self.assertIs(self.adapter.proof_registry, gateway_proof_ref)
        self.assertIs(self.adapter.evidence_registry, gateway_evidence_ref)
        self.assertIs(self.evidence.proof_registry, self.proof)
        self.assertEqual(self.proof.claims[0].status, "UNDER_REVIEW")
        self.assertEqual(self.evidence.resolve_evidence("ev-1").evidence_id, "ev-1")
        self.assertTrue(self.adapter.verify()["valid"])

    def test_snapshots_are_versioned_and_optimistically_locked(self):
        first = self.adapter.save(expected_version=0)
        self.proof.claims = [
            Claim("claim-rh", "Updated exact target", "UNDER_REVIEW",
                  evidence_ids=("ev-1",), provenance=("source:campaign",))
        ]
        second = self.adapter.save(expected_version=1)
        self.assertEqual((first["version"], second["version"]), (1, 2))
        with self.assertRaisesRegex(SnapshotConcurrencyError, "stale expected_version"):
            self.adapter.save(expected_version=1)
        self.assertEqual(self.adapter.restore(version=1)["version"], 1)
        self.assertEqual(self.proof.claims[0].statement, "Exact registered RH target")

    def test_snapshot_tampering_blocks_restore_without_partial_mutation(self):
        self.adapter.save()
        original_claims = list(self.proof.claims)
        with self.adapter._connect() as db:
            db.execute("DROP TRIGGER irrl_registry_snapshots_no_update")
            db.execute(
                "UPDATE irrl_registry_snapshots SET payload_json='{}' WHERE version=1"
            )
        with self.assertRaisesRegex(RegistrySnapshotError, "snapshot chain invalid"):
            self.adapter.restore()
        self.assertEqual(self.proof.claims, original_claims)
        self.assertFalse(self.adapter.verify()["valid"])

    def test_inconsistent_registry_objects_are_rejected(self):
        other = CampaignEvidenceRegistry(ProofRegistry())
        with self.assertRaisesRegex(RegistrySnapshotError, "must share"):
            PersistentRegistryAdapter(self.database, self.proof, other)

    def test_invalid_proof_registry_is_not_persisted(self):
        self.proof.claims = [
            Claim("claim-rh", " ", "UNDER_REVIEW", evidence_ids=("ev-1",))
        ]
        with self.assertRaisesRegex(RegistrySnapshotError, "proof registry invalid"):
            self.adapter.save()
        self.assertEqual(self.adapter.verify()["latest_version"], 0)


if __name__ == "__main__":
    unittest.main()
