from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_workflow_run_coverage import validate  # noqa: E402


GUARD = (
    "    if: github.event_name != 'workflow_run' || "
    "github.event.workflow_run.name != github.workflow\n"
)


class WorkflowRunCoverageTests(unittest.TestCase):
    def write_workflow(
        self, directory: Path, filename: str, name: str, extra: str = ""
    ) -> None:
        (directory / filename).write_text(
            f"name: {name}\n{extra}", encoding="utf-8"
        )

    def setup_wildcard(self, directory: Path, guard: bool = True) -> None:
        condition = GUARD if guard else ""
        self.write_workflow(
            directory,
            "curriculum-evidence.yml",
            "Curriculum Evidence Intake",
            '"on":\n  workflow_run:\n    workflows:\n'
            "      - '*'\n      - '!Curriculum Evidence Intake'\n"
            "    types: [completed]\n"
            "jobs:\n  capture:\n" + condition,
        )
        self.write_workflow(directory, "ci.yml", "CI")

    def test_wildcard_covers_repository_workflows_with_event_level_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.setup_wildcard(directory)
            self.assertEqual(validate(directory), [])

    def test_missing_job_level_self_event_guard_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.setup_wildcard(directory, guard=False)
            errors = validate(directory)
            self.assertTrue(any("self-event guard" in error for error in errors))

    def test_missing_event_level_self_exclusion_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(
                directory,
                "curriculum-evidence.yml",
                "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n'
                "      - '*'\n    types: [completed]\n"
                "jobs:\n  capture:\n" + GUARD,
            )
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(
                any("exclude its own workflow at event-filter level" in e for e in errors)
            )

    def test_positive_pattern_after_exclusion_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(
                directory,
                "curriculum-evidence.yml",
                "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n'
                "      - '*'\n      - '!Curriculum Evidence Intake'\n"
                "      - 'Curriculum*'\n    types: [completed]\n"
                "jobs:\n  capture:\n" + GUARD,
            )
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(any("exactly ['*'" in e for e in errors))

    def test_direct_self_subscription_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(
                directory,
                "curriculum-evidence.yml",
                "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n'
                "      - 'Curriculum Evidence Intake'\n"
                "    types: [completed]\n"
                "jobs:\n  capture:\n" + GUARD,
            )
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(
                any("exclude its own workflow at event-filter level" in e for e in errors)
            )

    def test_explicit_filter_over_github_limit_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            names = "".join(f"      - 'Workflow {i}'\n" for i in range(21))
            self.write_workflow(
                directory,
                "curriculum-evidence.yml",
                "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n'
                + names
                + "    types: [completed]\n"
                "jobs:\n  capture:\n" + GUARD,
            )
            errors = validate(directory)
            self.assertTrue(any("at most 20" in error for error in errors))

    def test_partial_allowlist_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.write_workflow(
                directory,
                "curriculum-evidence.yml",
                "Curriculum Evidence Intake",
                '"on":\n  workflow_run:\n    workflows:\n'
                "      - 'CI'\n    types: [completed]\n"
                "jobs:\n  capture:\n" + GUARD,
            )
            self.write_workflow(directory, "ci.yml", "CI")
            errors = validate(directory)
            self.assertTrue(any("exactly ['*'" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
