from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_workflow_run_coverage import validate  # noqa: E402


GUARD = "    if: github.event_name != 'workflow_run' || github.event.workflow_run.name != 'Curriculum Evidence Intake'\n"


class WorkflowRunCoverageTests(unittest.TestCase):
    def write_workflow(self, directory: Path, filename: str, name: str, extra: str = "") -> None:
        (directory / filename).write_text(f"name: {name}\n{extra}", encoding="utf-8")

    def test_wildcard_trigger_covers_all_workflows_without_a_finite_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    types: [completed]\njobs:\n  capture:\n' + GUARD)
            self.write_workflow(directory, "ci.yml", "CI")
            self.write_workflow(directory, "new.yml", "New workflow added later")
            self.assertEqual(validate(directory), [])

    def test_wildcard_trigger_requires_self_event_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    types: [completed]\n')
            errors = validate(directory)
            self.assertTrue(any("self-event guard" in error for error in errors))

    def test_explicit_list_rejects_self_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n      - "Curriculum Evidence Intake"\n      - "CI"\n    types: [completed]\n')
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(any("Curriculum Evidence Intake" in error for error in errors))

    def test_explicit_list_over_twenty_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            names = "".join(f'      - "Workflow {i}"\n' for i in range(21))
            self.write_workflow(directory, "curriculum-evidence.yml", "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n' + names + '    types: [completed]\n')
            with self.assertRaisesRegex(ValueError, "20-workflow limit"):
                validate(directory)


if __name__ == "__main__":
    unittest.main()
