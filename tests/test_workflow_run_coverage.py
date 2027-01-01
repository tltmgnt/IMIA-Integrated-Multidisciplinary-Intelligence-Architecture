from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_workflow_run_coverage import validate  # noqa: E402


class WorkflowRunCoverageTests(unittest.TestCase):
    def write_workflow(self, directory: Path, filename: str, name: str, extra: str = "") -> None:
        (directory / filename).write_text(f"name: {name}\n{extra}", encoding="utf-8")

    def test_intake_workflow_is_excluded_from_its_own_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n      - "CI"\n    types: [completed]\n')
            self.write_workflow(directory, "ci.yml", "CI")
            self.assertEqual(validate(directory), [])

    def test_missing_external_workflow_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n      - "Other workflow"\n    types: [completed]\n')
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(any("CI" in error for error in errors))

    def test_self_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n      - "Curriculum Evidence Intake"\n      - "CI"\n    types: [completed]\n')
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(any("Curriculum Evidence Intake" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
