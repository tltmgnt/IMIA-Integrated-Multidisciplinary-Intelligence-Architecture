from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("e14_agentic_controller", ROOT / "tools/e14_agentic_controller.py")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class TestE14AgenticController(unittest.TestCase):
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
                'IMIA_SCOPE {"schema":"imia.lean.declaration-scope.v1","modules":["A"],"skipped_declarations":[],"candidate_declarations":2,"exported_declarations":2,"scope":"fixture","skipped_without_source_range":0}\n',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate exported"):
                MODULE.verify_scope(log, report)


if __name__ == "__main__":
    unittest.main()
