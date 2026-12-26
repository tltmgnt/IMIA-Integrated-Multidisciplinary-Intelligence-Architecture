from __future__ import annotations

import importlib.util
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_full_research_cycle.py"
SPEC = importlib.util.spec_from_file_location("imia_full_cycle_test_target", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class FullCycleOrchestratorTests(unittest.TestCase):
    def test_replay_failure_is_recorded_and_other_campaigns_continue(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
                {"id": "P1-B", "name": "B", "repository": "https://github.com/b/b.git",
                 "commit": "b" * 40, "commands": []},
            ],
        }
        imia_report = {
            "run_id": "unit-test-run", "campaigns": [{"problem_id": "test"}],
            "counts": {"campaigns": 1}, "assurance": "BLOCKED",
            "cross_problem": [], "digest": "d" * 64,
        }

        def fake_run_campaign(campaign, root, timeout, git_timeout):
            if campaign["id"] == "P1-A":
                raise RuntimeError("simulated failure")
            return {"campaign_id": "P1-B", "status": "passed", "commands": []}

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            output = root / "out"
            with patch.object(MODULE, "run_cycle", return_value=imia_report), \
                 patch.object(MODULE, "write_cycle", side_effect=lambda report, directory: Path(directory) / "unit-test-run"), \
                 patch.object(MODULE, "run_campaign", side_effect=fake_run_campaign):
                result = MODULE.execute_cycle(
                    output, manifest_path, researchos_assurance=False
                )
            self.assertEqual(result["external_replay"]["campaign_results"][0]["status"], "failed")
            self.assertEqual(result["external_replay"]["campaign_results"][1]["status"], "passed")
            self.assertEqual(result["status"], "completed_with_replay_failures")
            self.assertFalse(result["mathematical_solution_claims"])
            self.assertEqual(result["independent_reproductions_accepted"], 0)
            saved = json.loads((output / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["digest"], result["digest"])

    def test_rejects_unknown_campaign_before_execution(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [{"id": "P1-A", "name": "A",
                           "repository": "https://github.com/a/a.git",
                           "commit": "a" * 40, "commands": []}],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "P1-UNKNOWN"):
                MODULE.execute_cycle(root / "out", path, ["P1-UNKNOWN"],
                                     researchos_assurance=False)


    def test_campaign_replays_use_bounded_parallel_workers(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": f"P1-{i}", "name": f"Campaign {i}",
                 "repository": f"https://github.com/a/{i}.git",
                 "commit": str(i) * 40, "commands": []}
                for i in range(1, 7)
            ],
        }
        imia_report = {
            "run_id": "parallel-test", "campaigns": [{"problem_id": "test"}],
            "counts": {"campaigns": 1}, "assurance": "BLOCKED",
            "cross_problem": [], "digest": "e" * 64,
        }
        active = 0
        peak = 0
        lock = threading.Lock()

        def fake_run_campaign(campaign, root, timeout, git_timeout):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
            time.sleep(0.03)
            with lock:
                active -= 1
            return {"campaign_id": campaign["id"], "status": "passed", "commands": []}

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle", side_effect=lambda report, directory: Path(directory) / "parallel-test"),
                patch.object(MODULE, "run_campaign", side_effect=fake_run_campaign),
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    parallel_campaigns=3,
                )
        self.assertEqual(peak, 3)
        self.assertEqual(result["external_replay"]["parallelism"], 3)
        self.assertEqual(result["status"], "completed")


    def test_unexpected_campaign_exception_isolated_and_timed(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
                {"id": "P1-B", "name": "B", "repository": "https://github.com/b/b.git",
                 "commit": "b" * 40, "commands": []},
            ],
        }
        imia_report = {
            "run_id": "isolation-test", "campaigns": [{"problem_id": "test"}],
            "counts": {"campaigns": 1}, "assurance": "BLOCKED",
            "cross_problem": [], "digest": "f" * 64,
        }

        def fake_run_campaign(campaign, root, timeout, git_timeout):
            if campaign["id"] == "P1-A":
                raise OSError("simulated unexpected I/O failure")
            return {"campaign_id": "P1-B", "status": "passed", "commands": []}

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle", side_effect=lambda report, directory: Path(directory) / "isolation-test"),
                patch.object(MODULE, "run_campaign", side_effect=fake_run_campaign),
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    parallel_campaigns=2,
                )

        campaigns = result["external_replay"]["campaign_results"]
        self.assertEqual([item["campaign_id"] for item in campaigns], ["P1-A", "P1-B"])
        self.assertEqual([item["status"] for item in campaigns], ["failed", "passed"])
        self.assertTrue(all(item["orchestrator_duration_seconds"] >= 0 for item in campaigns))
        self.assertGreaterEqual(result["external_replay"]["wall_time_seconds"], 0)


    def test_resume_reuses_only_hash_verified_passed_campaign(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            resume_root = root / "prior-artifact"
            replay = resume_root / "external-replay"
            attempt_dir = replay / "attempts" / "P1-A" / "attempt-1" / "P1-A" / "logs"
            attempt_dir.mkdir(parents=True)
            (attempt_dir / "evidence.log").write_text("verified", encoding="utf-8")
            (replay / "manifest.json").write_bytes(manifest_path.read_bytes())
            campaign = manifest["campaigns"][0]
            record = {
                "campaign_id": "P1-A", "status": "passed", "attempt_count": 1,
                "attempt_history": [{"attempt": 1, "status": "passed"}],
                "campaign_identity_sha256": MODULE.canonical_digest(campaign),
                "evidence_sha256": MODULE.directory_sha256(replay / "attempts" / "P1-A"),
            }
            previous = {
                "manifest_sha256": MODULE.sha256(replay / "manifest.json"),
                "toolchain_identity": MODULE.toolchain_identity(),
                "campaign_results": [record],
            }
            (replay / "results.json").write_text(json.dumps(previous), encoding="utf-8")
            imia_report = {
                "run_id": "resume-test", "campaigns": [{"problem_id": "test"}],
                "counts": {"campaigns": 1}, "assurance": "BLOCKED",
                "cross_problem": [], "digest": "b" * 64,
            }
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle",
                             side_effect=lambda report, directory: Path(directory) / "resume-test"),
                patch.object(MODULE, "run_campaign",
                             side_effect=AssertionError("verified campaign was replayed")),
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    resume_from=resume_root, resume_source_run_id="12345",
                )
        resumed = result["external_replay"]["campaign_results"][0]
        self.assertTrue(resumed["resumed"])
        self.assertEqual(resumed["resumed_from_run_id"], "12345")
        self.assertEqual(result["external_replay"]["resumed_campaigns"], ["P1-A"])


    def test_tampered_resume_evidence_is_not_reused(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            resume_root = root / "prior-artifact"
            replay = resume_root / "external-replay"
            attempt_dir = replay / "attempts" / "P1-A" / "attempt-1" / "P1-A" / "logs"
            attempt_dir.mkdir(parents=True)
            log = attempt_dir / "evidence.log"
            log.write_text("original", encoding="utf-8")
            (replay / "manifest.json").write_bytes(manifest_path.read_bytes())
            campaign = manifest["campaigns"][0]
            record = {
                "campaign_id": "P1-A", "status": "passed", "attempt_count": 1,
                "attempt_history": [{"attempt": 1, "status": "passed"}],
                "campaign_identity_sha256": MODULE.canonical_digest(campaign),
                "evidence_sha256": MODULE.directory_sha256(replay / "attempts" / "P1-A"),
            }
            log.write_text("tampered", encoding="utf-8")
            previous = {
                "manifest_sha256": MODULE.sha256(replay / "manifest.json"),
                "toolchain_identity": MODULE.toolchain_identity(),
                "campaign_results": [record],
            }
            (replay / "results.json").write_text(json.dumps(previous), encoding="utf-8")
            imia_report = {
                "run_id": "tamper-test", "campaigns": [{"problem_id": "test"}],
                "counts": {"campaigns": 1}, "assurance": "BLOCKED",
                "cross_problem": [], "digest": "c" * 64,
            }
            def rerun(campaign, attempt_root, timeout, git_timeout):
                logs = attempt_root / campaign["id"] / "logs"
                logs.mkdir(parents=True)
                (logs / "fresh.log").write_text("fresh", encoding="utf-8")
                return {"campaign_id": campaign["id"], "status": "passed", "commands": [],
                        "result_boundary": "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION"}
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle",
                             side_effect=lambda report, directory: Path(directory) / "tamper-test"),
                patch.object(MODULE, "run_campaign", side_effect=rerun) as replay_mock,
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    resume_from=resume_root,
                )
        self.assertEqual(replay_mock.call_count, 1)
        self.assertFalse(result["external_replay"]["campaign_results"][0]["resumed"])
        self.assertEqual(result["external_replay"]["campaign_results"][0]["attempt_count"], 2)


    def test_only_failed_campaign_is_retried_and_first_attempt_is_preserved(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
                {"id": "P1-B", "name": "B", "repository": "https://github.com/b/b.git",
                 "commit": "b" * 40, "commands": []},
            ],
        }
        imia_report = {
            "run_id": "retry-test", "campaigns": [{"problem_id": "test"}],
            "counts": {"campaigns": 1}, "assurance": "BLOCKED",
            "cross_problem": [], "digest": "a" * 64,
        }
        calls = {"P1-A": 0, "P1-B": 0}

        def fake_run_campaign(campaign, root, timeout, git_timeout):
            cid = campaign["id"]
            calls[cid] += 1
            if cid == "P1-A" and calls[cid] == 1:
                return {"campaign_id": cid, "status": "failed",
                        "failure_reason": "transient", "commands": []}
            return {"campaign_id": cid, "status": "passed", "commands": []}

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle", side_effect=lambda report, directory: Path(directory) / "retry-test"),
                patch.object(MODULE, "run_campaign", side_effect=fake_run_campaign),
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    parallel_campaigns=2, max_campaign_attempts=2,
                )

        self.assertEqual(calls, {"P1-A": 2, "P1-B": 1})
        records = result["external_replay"]["campaign_results"]
        self.assertEqual([record["status"] for record in records], ["passed", "passed"])
        self.assertEqual(records[0]["attempt_count"], 2)
        self.assertEqual(records[1]["attempt_count"], 1)
        self.assertEqual(records[0]["attempt_history"][0]["status"], "failed")
        self.assertEqual(records[0]["attempt_history"][1]["status"], "passed")


    def test_resume_uses_completed_campaign_checkpoint_without_final_results(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            resume_root = root / "interrupted-artifact"
            replay = resume_root / "external-replay"
            checkpoint_dir = replay / "checkpoints"
            attempt_dir = replay / "attempts" / "P1-A" / "attempt-1" / "P1-A" / "logs"
            attempt_dir.mkdir(parents=True)
            (attempt_dir / "evidence.log").write_text("verified", encoding="utf-8")
            (replay / "manifest.json").write_bytes(manifest_path.read_bytes())
            campaign = manifest["campaigns"][0]
            record = {
                "campaign_id": "P1-A", "status": "passed", "attempt_count": 1,
                "attempt_history": [{"attempt": 1, "status": "passed"}],
                "campaign_identity_sha256": MODULE.canonical_digest(campaign),
                "evidence_sha256": MODULE.directory_sha256(replay / "attempts" / "P1-A"),
            }
            checkpoint_dir.mkdir(parents=True)
            MODULE.atomic_write_json(checkpoint_dir / "metadata.json", {
                "schema": "imia.campaign-checkpoints.v1",
                "manifest_sha256": MODULE.sha256(replay / "manifest.json"),
                "toolchain_identity": MODULE.toolchain_identity(),
                "selected_campaigns": ["P1-A"],
            })
            MODULE.atomic_write_json(checkpoint_dir / "campaign-P1-A.json", record)
            imia_report = {
                "run_id": "checkpoint-resume-test", "campaigns": [{"problem_id": "test"}],
                "counts": {"campaigns": 1}, "assurance": "BLOCKED",
                "cross_problem": [], "digest": "d" * 64,
            }
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle",
                             side_effect=lambda report, directory: Path(directory) / "checkpoint-resume-test"),
                patch.object(MODULE, "run_campaign",
                             side_effect=AssertionError("checkpointed campaign was replayed")),
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    resume_from=resume_root, resume_source_run_id="98765",
                )
        resumed = result["external_replay"]["campaign_results"][0]
        self.assertTrue(resumed["resumed"])
        self.assertEqual(resumed["resumed_from_run_id"], "98765")
        self.assertEqual(result["external_replay"]["resumed_campaigns"], ["P1-A"])

    def test_interrupted_running_campaign_advances_attempt_and_preserves_history(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [
                {"id": "P1-A", "name": "A", "repository": "https://github.com/a/a.git",
                 "commit": "a" * 40, "commands": []},
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            resume_root = root / "interrupted-artifact"
            replay = resume_root / "external-replay"
            checkpoint_dir = replay / "checkpoints"
            partial = replay / "attempts" / "P1-A" / "attempt-1"
            partial.mkdir(parents=True)
            (partial / "partial.log").write_text("incomplete attempt", encoding="utf-8")
            (replay / "manifest.json").write_bytes(manifest_path.read_bytes())
            checkpoint_dir.mkdir(parents=True)
            MODULE.atomic_write_json(checkpoint_dir / "metadata.json", {
                "schema": "imia.campaign-checkpoints.v1",
                "manifest_sha256": MODULE.sha256(replay / "manifest.json"),
                "toolchain_identity": MODULE.toolchain_identity(),
                "selected_campaigns": ["P1-A"],
            })
            MODULE.atomic_write_json(checkpoint_dir / "campaign-P1-A.json", {
                "campaign_id": "P1-A", "status": "running", "active_attempt": 1,
                "attempt_count": 0, "attempt_history": [],
            })
            imia_report = {
                "run_id": "interrupted-resume-test", "campaigns": [{"problem_id": "test"}],
                "counts": {"campaigns": 1}, "assurance": "BLOCKED",
                "cross_problem": [], "digest": "e" * 64,
            }
            def rerun(campaign, attempt_root, timeout, git_timeout):
                self.assertEqual(attempt_root.name, "attempt-2")
                return {"campaign_id": campaign["id"], "status": "passed", "commands": []}
            with (
                patch.object(MODULE, "run_cycle", return_value=imia_report),
                patch.object(MODULE, "write_cycle",
                             side_effect=lambda report, directory: Path(directory) / "interrupted-resume-test"),
                patch.object(MODULE, "run_campaign", side_effect=rerun),
            ):
                result = MODULE.execute_cycle(
                    root / "out", manifest_path, researchos_assurance=False,
                    resume_from=resume_root, resume_source_run_id="54321",
                )
        record = result["external_replay"]["campaign_results"][0]
        self.assertEqual(record["attempt_count"], 2)
        self.assertEqual(record["attempt_history"][0]["status"], "interrupted")
        self.assertEqual(record["attempt_history"][1]["status"], "passed")


    def test_campaign_checkpoints_and_progress_are_published(self):
        manifest = {
            "schema": "imia.external-replay-manifest.v1",
            "campaigns": [{"id": "P1-A", "name": "A",
                           "repository": "https://github.com/a/a.git",
                           "commit": "a" * 40, "commands": []}],
        }
        report = {"run_id": "checkpoint-test", "campaigns": [{"problem_id": "test"}],
                  "counts": {"campaigns": 1}, "assurance": "BLOCKED",
                  "cross_problem": [], "digest": "d" * 64}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with (
                patch.object(MODULE, "run_cycle", return_value=report),
                patch.object(MODULE, "write_cycle", side_effect=lambda value, directory: Path(directory) / "checkpoint-test"),
                patch.object(MODULE, "run_campaign", return_value={
                    "campaign_id": "P1-A", "status": "passed", "commands": []}),
            ):
                MODULE.execute_cycle(root / "out", manifest_path, researchos_assurance=False)
            replay = root / "out" / "external-replay"
            progress = json.loads((replay / "progress.json").read_text(encoding="utf-8"))
            partial = json.loads((replay / "results.json").read_text(encoding="utf-8"))
            campaign = json.loads((replay / "P1-A.result.json").read_text(encoding="utf-8"))
        self.assertEqual(progress["status"], "completed")
        self.assertEqual(progress["completed_campaigns"], ["P1-A"])
        self.assertEqual(partial["completed_campaign_count"], 1)
        self.assertEqual(campaign["status"], "passed")

if __name__ == "__main__":
    unittest.main()

