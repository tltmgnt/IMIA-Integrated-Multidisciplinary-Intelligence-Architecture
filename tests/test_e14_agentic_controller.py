from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("e14_agentic_controller", ROOT / "tools/e14_agentic_controller.py")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class TestE14AgenticController(unittest.TestCase):
    def test_gate_receipts_default_to_an_empty_dependency_array(self):
        result = MODULE.GateResult("source_head_stability", [], ".", "PASS", 0, "", "", 0)
        self.assertEqual(result.dependencies, [])

    def test_import_is_inert_and_does_not_execute_commands(self):
        self.assertTrue(callable(MODULE.execute))
        self.assertEqual(MODULE.ROOT, ROOT)

    def test_gate_receipt_binds_command_exit_and_output_digests(self):
        result, stdout, stderr = MODULE.run_gate(
            "python_version", ["python3", "--version"], ROOT
        )
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(len(result.stdout_sha256), 64)
        self.assertEqual(len(result.stderr_sha256), 64)
        self.assertGreaterEqual(result.duration_ms, 0)
        self.assertTrue(stdout.strip())

    def test_failed_command_is_not_pass(self):
        result, _, _ = MODULE.run_gate(
            "expected_failure", ["python3", "-c", "raise SystemExit(7)"], ROOT
        )
        self.assertEqual(result.status, "FAIL")
        self.assertEqual(result.exit_code, 7)

    def test_execution_refuses_a_mismatched_expected_head_before_any_gate(self):
        with patch.object(MODULE, "git", return_value="a" * 40):
            with self.assertRaisesRegex(RuntimeError, "checkout SHA mismatch"):
                MODULE.execute(Path("/tmp/e14-test-artifacts"), "b" * 40)

    def test_fixture_export_requires_expected_declaration_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "fixture.log"
            log.write_text('{"declaration":"only.one"}\\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing required markers"):
                MODULE.verify_fixture_output(log)

    def test_scope_validator_rejects_missing_scope_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "export.log"
            report = Path(tmp) / "scope.json"
            log.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "one scope summary"):
                MODULE.verify_scope(log, report)

    def test_scope_validator_rejects_duplicate_declaration_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "export.log"
            report = Path(tmp) / "scope.json"
            log.write_text(
                'IMIA_DEPS {"declaration":"A.x","module":"A","unresolved_dependencies":[]}\n'
                'IMIA_DEPS {"declaration":"A.x","module":"A","unresolved_dependencies":[]}\n'
                'IMIA_SCOPE {"schema":"imia.lean.declaration-scope.v1","modules":["A"],"imported_modules":["A"],"skipped_declarations":[],"candidate_declarations":2,"exported_declarations":2,"scope":"fixture","skipped_without_source_range":0}\n',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate exported"):
                MODULE.verify_scope(log, report)


    def test_scope_accepts_direct_import_module_with_no_declarations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "IMIA.lean").write_text(
                "import IMIA.Example.HasDeclarations\\n"
                "import IMIA.Example.EmptyFixtures\\n",
                encoding="utf-8",
            )
            log = root / "export.log"
            report = root / "scope.json"
            log.write_text(
                'IMIA_DEPS {"declaration":"IMIA.Example.HasDeclarations.theoremA","module":"IMIA.Example.HasDeclarations","unresolved_dependencies":[]}\\n'
                'IMIA_SCOPE {"schema":"imia.lean.declaration-scope.v1","modules":["IMIA.Example.HasDeclarations"],"imported_modules":["IMIA.Example.EmptyFixtures","IMIA.Example.HasDeclarations"],"skipped_declarations":[],"candidate_declarations":1,"exported_declarations":1,"scope":"fixture","skipped_without_source_range":0}\\n',
                encoding="utf-8",
            )
            with patch.object(MODULE, "LEAN_ROOT", root), patch.object(MODULE, "git", return_value="a" * 40):
                ok, _ = MODULE.verify_scope(log, report)
            self.assertTrue(ok)
            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertIn("IMIA.Example.EmptyFixtures", payload["root_import_modules"])
            self.assertIn("IMIA.Example.EmptyFixtures", payload["imported_modules"])
            self.assertNotIn("IMIA.Example.EmptyFixtures", payload["modules"])

    def test_scope_rejects_root_import_missing_from_import_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "IMIA.lean").write_text("import IMIA.Example.Missing\\n", encoding="utf-8")
            log = root / "export.log"
            report = root / "scope.json"
            log.write_text(
                'IMIA_SCOPE {"schema":"imia.lean.declaration-scope.v1","modules":[],"imported_modules":[],"skipped_declarations":[],"candidate_declarations":0,"exported_declarations":0,"scope":"fixture","skipped_without_source_range":0}\\n',
                encoding="utf-8",
            )
            with patch.object(MODULE, "LEAN_ROOT", root):
                with self.assertRaisesRegex(ValueError, "aggregate root imports absent from Lean imported-module graph"):
                    MODULE.verify_scope(log, report)

    def valid_dossier(self):
        dependencies = MODULE.REQUIRED_DEPENDENCIES
        return {
            "schema": "imia.e14.agentic_assurance_dossier.v1",
            "head_sha": "a" * 40,
            "expected_head_sha": "a" * 40,
            "artifact_dir": tempfile.gettempdir(),
            "head_unchanged": True,
            "mathematical_validity": "NOT_ASSESSED",
            "independent_reproduction": "NOT_PERFORMED_BY_THIS_RUNNER",
            "human_approval": "NOT_REQUESTED_OR_GRANTED",
            "disposition": "REVALIDATE",
            "gates": [
                {"gate_id": gate, "status": "PASS", "exit_code": 0,
                 "stdout_sha256": "", "stderr_sha256": "",
                 "dependencies": dependencies[gate]}
                for gate in MODULE.REQUIRED_GATES
            ],
        }

    def test_dossier_requires_every_mandatory_gate(self):
        dossier = self.valid_dossier()
        dossier["gates"].pop()
        with self.assertRaisesRegex(ValueError, "gate coverage mismatch"):
            MODULE.validate_dossier(dossier)

    def test_local_preflight_cannot_self_accept(self):
        dossier = self.valid_dossier()
        dossier["disposition"] = "ACCEPT"
        with self.assertRaisesRegex(ValueError, "must be REVALIDATE"):
            MODULE.validate_dossier(dossier)

    def test_dossier_rejects_stale_expected_head(self):
        dossier = self.valid_dossier()
        dossier["expected_head_sha"] = "b" * 40
        with self.assertRaisesRegex(ValueError, "expected exact PR head"):
            MODULE.validate_dossier(dossier)

    def test_dossier_rejects_dependency_cycles(self):
        dossier = self.valid_dossier()
        by_id = {row["gate_id"]: row for row in dossier["gates"]}
        by_id["python_registry"]["dependencies"] = ["python_registry_tests"]
        by_id["python_registry_tests"]["dependencies"] = ["python_registry"]
        expected = dict(MODULE.REQUIRED_DEPENDENCIES)
        expected["python_registry"] = ["python_registry_tests"]
        with patch.object(MODULE, "REQUIRED_DEPENDENCIES", expected):
            with self.assertRaisesRegex(ValueError, "contains a cycle"):
                MODULE.validate_dossier(dossier)

    def test_dossier_rejects_missing_required_dependency_edge(self):
        dossier = self.valid_dossier()
        by_id = {row["gate_id"]: row for row in dossier["gates"]}
        by_id["inventory_generate"]["dependencies"] = ["lean_repository_export"]
        with self.assertRaisesRegex(ValueError, "required assurance DAG"):
            MODULE.validate_dossier(dossier)

    def test_dossier_rejects_unknown_expected_head_format(self):
        dossier = self.valid_dossier()
        dossier["head_sha"] = "A" * 40
        dossier["expected_head_sha"] = "A" * 40
        with self.assertRaisesRegex(ValueError, "lowercase full Git commit SHA"):
            MODULE.validate_dossier(dossier)

    def test_dependent_gate_cannot_pass_when_prerequisite_failed(self):
        dossier = self.valid_dossier()
        by_id = {row["gate_id"]: row for row in dossier["gates"]}
        by_id["python_registry"]["status"] = "FAIL"
        by_id["python_registry"]["exit_code"] = 1
        by_id["python_registry_tests"]["dependencies"] = ["python_registry"]
        dossier["disposition"] = "BLOCK"
        with self.assertRaisesRegex(ValueError, "cannot PASS while a prerequisite"):
            MODULE.validate_dossier(dossier)

    def test_dossier_rejects_tampered_artifact_digest(self):
        dossier = self.valid_dossier()
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "gate.log"
            artifact.write_text("actual output", encoding="utf-8")
            dossier["gates"][0]["stdout_artifact"] = str(artifact)
            dossier["gates"][0]["stdout_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                MODULE.validate_dossier(dossier)

    def test_dossier_rejects_artifact_path_escape(self):
        dossier = self.valid_dossier()
        outside = Path("/etc/hosts")
        if not outside.is_file():
            self.skipTest("outside-root fixture is unavailable")
        dossier["gates"][0]["stdout_artifact"] = str(outside)
        dossier["gates"][0]["stdout_sha256"] = MODULE.hashlib.sha256(outside.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "escapes the dossier artifact directory"):
            MODULE.validate_dossier(dossier)

    def test_dossier_rejects_pass_with_nonzero_exit(self):
        dossier = self.valid_dossier()
        dossier["gates"][0]["exit_code"] = 1
        with self.assertRaisesRegex(ValueError, "PASS requires exit code zero"):
            MODULE.validate_dossier(dossier)



if __name__ == "__main__":
    unittest.main()
