from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_six_campaign_artifacts import (
    CAMPAIGNS,
    REPLAY_IDS,
    ValidationError,
    canonical_digest,
    validate_artifact,
)


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def build_fixture(root: Path) -> None:
    cycle = root / "imia-cycle" / "run-1"
    replay = root / "external-replay"
    cycle.mkdir(parents=True)
    replay.mkdir(parents=True)

    campaign_records = []
    for campaign_id in CAMPAIGNS:
        record = {
            "problem_id": campaign_id,
            "solution_claim": False,
            "formal_proof": "NOT_RUN",
            "independent_reproduction": "NOT_RUN",
            "assurance": "BLOCKED",
        }
        campaign_records.append(record)
        write_json(cycle / f"{campaign_id}.json", record)

    cycle_report = {
        "schema": "imia.six-campaign-cycle/1",
        "run_id": "run-1",
        "campaigns": campaign_records,
        "solution_claim": False,
        "assurance": "BLOCKED",
        "cross_problem": [{"id": "H-OPS-001", "status": "PROPOSED"}],
    }
    cycle_report["digest"] = canonical_digest(cycle_report)
    write_json(cycle / "results.json", cycle_report)
    manifest = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(cycle.glob("*.json"))
    }
    write_json(cycle / "manifest.json", manifest)

    external_manifest = {
        "schema": "imia.external-replay-manifest.v1",
        "campaigns": [
            {"id": cid, "commit": str(i + 1) * 40}
            for i, cid in enumerate(REPLAY_IDS)
        ],
    }
    write_json(replay / "manifest.json", external_manifest)
    replay_records = []
    for i, cid in enumerate(REPLAY_IDS):
        record = {
            "campaign_id": cid,
            "requested_commit": str(i + 1) * 40,
            "status": "failed",
            "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
            "commands": [],
        }
        replay_records.append(record)
        write_json(replay / f"{cid}.result.json", record)
    aggregate = {
        "schema": "imia.external-replay-results.v1",
        "manifest_sha256": hashlib.sha256((replay / "manifest.json").read_bytes()).hexdigest(),
        "campaign_results": replay_records,
        "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
        "targets_solved": [],
        "independent_reproductions_accepted": 0,
        "expert_reviews_accepted": 0,
    }
    write_json(replay / "results.json", aggregate)

    master = {
        "schema": "imia.full-research-cycle-results.v1",
        "run_id": "master-1",
        "status": "completed_with_replay_failures",
        "execution_phases": [
            {"phase": "IMIA_SIX_TRACK_RESEARCH_CYCLE", "directory": "imia-cycle/run-1", "campaign_count": 6},
            {"phase": "PINNED_EXTERNAL_SOURCE_REPLAY", "directory": "external-replay", "campaign_count": 6},
        ],
        "result_boundary": "ORCHESTRATED_RESEARCH_AND_SOURCE_REPLAY_NOT_INDEPENDENT_PROOF",
        "mathematical_solution_claims": [],
        "independent_reproductions_accepted": 0,
        "formal_proofs_accepted": 0,
        "expert_reviews_accepted": 0,
        "cross_campaign_discovery": {"status": "PROPOSED_ONLY"},
    }
    master["digest"] = canonical_digest(master)
    write_json(root / "results.json", master)


class SixCampaignArtifactValidationTests(unittest.TestCase):
    def test_validates_all_six_and_preserves_claim_boundaries(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root)
            result = validate_artifact(root)
            self.assertEqual(result["validation"], "PASS")
            self.assertEqual(len(result["internal_campaigns"]), 6)
            self.assertEqual(len(result["external_campaigns"]), 6)
            self.assertEqual(result["claim_promotion"], "NOT_PERMITTED")

    def test_rejects_tampered_campaign_artifact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root)
            dossier = root / "imia-cycle" / "run-1" / f"{CAMPAIGNS[0]}.json"
            dossier.write_text('{"tampered": true}', encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "SHA-256 mismatch"):
                validate_artifact(root)

    def test_rejects_claim_promotion_in_campaign_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root)
            cycle = root / "imia-cycle" / "run-1"
            report_path = cycle / "results.json"
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["campaigns"][0]["solution_claim"] = True
            report["digest"] = canonical_digest(report)
            write_json(report_path, report)
            write_json(cycle / f"{CAMPAIGNS[0]}.json", report["campaigns"][0])
            manifest = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(cycle.glob("*.json")) if path.name != "manifest.json"
            }
            write_json(cycle / "manifest.json", manifest)
            with self.assertRaisesRegex(ValidationError, "solution claim must remain false"):
                validate_artifact(root)


if __name__ == "__main__":
    unittest.main()
