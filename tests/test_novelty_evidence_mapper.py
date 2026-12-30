from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from map_novelty_evidence import _resolve_under_root, map_register  # noqa: E402

TICK = chr(96)


class NoveltyEvidenceMapperTests(unittest.TestCase):
    def test_maps_all_headings_and_paths_without_claim_promotion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "src").mkdir()
            (root / "src" / "gap.py").write_text("# implementation\\n", encoding="utf-8")
            register = root / "register.md"
            register.write_text(
                "# Register\\n"
                "### N-001 — Gap analysis\\n"
                "**Evidence:** " + TICK + "src/gap.py" + TICK + ", "
                + TICK + "tests/test_gap.py" + TICK + ", PR #42.\\n"
                "**Status:** Implemented foundation.\\n\\n"
                "### N-002 — Planned capability\\n"
                "**Evidence:** roadmap discussion only.\\n",
                encoding="utf-8",
            )
            report = map_register(root, register)
        self.assertEqual(report["cluster_count"], 2)
        first, second = report["clusters"]
        self.assertEqual(first["existing_paths"], ["src/gap.py"])
        self.assertEqual(first["missing_paths"], ["tests/test_gap.py"])
        self.assertEqual(first["referenced_pr_numbers"], [42])
        self.assertEqual(first["path_disposition"], "PARTIAL_PATH_COVERAGE")
        self.assertEqual(first["implementation_status"], "NOT_ASSESSED_BY_PATH_EXISTENCE")
        self.assertEqual(first["ci_status"], "NOT_QUERIED")
        self.assertEqual(second["path_disposition"], "NO_REPOSITORY_PATH_CITED")

    def test_rejects_evidence_path_escape_as_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            register = root / "register.md"
            register.write_text(
                "### N-003 — Unsafe path\\n**Evidence:** "
                + TICK + "../outside.py" + TICK + ".\\n",
                encoding="utf-8",
            )
            report = map_register(root, register)
        self.assertEqual(report["clusters"][0]["missing_paths"], ["../outside.py"])

    def test_rejects_register_path_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "root"
            root.mkdir()
            outside = Path(temp) / "outside.md"
            outside.write_text("# outside\\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inside repository root"):
                map_register(root, outside)

    def test_rejects_output_path_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "root"
            root.mkdir()
            with self.assertRaisesRegex(ValueError, "inside repository root"):
                _resolve_under_root(root, Path("../outside.json"), "output")

    def test_empty_register_has_zero_clusters(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            register = root / "register.md"
            register.write_text("# Empty\\n", encoding="utf-8")
            self.assertEqual(map_register(root, register)["cluster_count"], 0)


if __name__ == "__main__":
    unittest.main()
