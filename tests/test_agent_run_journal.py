import json
import tempfile
import unittest
from pathlib import Path

from imia.agent_run_journal import AgentRunJournal, JournalIntegrityError


class AgentRunJournalTests(unittest.TestCase):
    def test_appends_and_reloads_hash_chained_records(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = AgentRunJournal(Path(directory) / "runs.jsonl")
            first = journal.append({"run_id": "run-1", "completed": True})
            second = journal.append({"run_id": "run-2", "completed": False})
            records = journal.read_all()
            self.assertEqual([item["sequence"] for item in records], [1, 2])
            self.assertEqual(second["previous_hash"], first["record_hash"])
            self.assertEqual(journal.get("run-2")["completed"], False)

    def test_rejects_duplicate_run_id(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = AgentRunJournal(Path(directory) / "runs.jsonl")
            journal.append({"run_id": "same"})
            with self.assertRaisesRegex(ValueError, "already exists"):
                journal.append({"run_id": "same"})

    def test_detects_payload_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            journal = AgentRunJournal(path)
            journal.append({"run_id": "run-1", "statement": "original"})
            record = json.loads(path.read_text(encoding="utf-8"))
            record["payload"]["statement"] = "altered"
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            with self.assertRaises(JournalIntegrityError):
                journal.read_all()

    def test_detects_reordering_or_chain_break(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            journal = AgentRunJournal(path)
            journal.append({"run_id": "run-1"})
            journal.append({"run_id": "run-2"})
            lines = path.read_text(encoding="utf-8").splitlines()
            path.write_text("\n".join(reversed(lines)) + "\n", encoding="utf-8")
            with self.assertRaises(JournalIntegrityError):
                journal.read_all()

    def test_rejects_non_json_payload_before_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            journal = AgentRunJournal(path)
            with self.assertRaises(TypeError):
                journal.append({"run_id": "run-1", "bad": object()})
            self.assertFalse(path.exists())


    def test_rejects_non_integer_sequence_even_when_numerically_equal(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            journal = AgentRunJournal(path)
            journal.append({"run_id": "run-1"})
            record = json.loads(path.read_text(encoding="utf-8"))
            record["sequence"] = True
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(JournalIntegrityError, "invalid journal record at line 1"):
                journal.read_all()

    def test_rejects_invalid_utf8_as_journal_integrity_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runs.jsonl"
            path.write_bytes(bytes((0xff, 0xfe, 0x0a)))
            journal = AgentRunJournal(path)
            with self.assertRaisesRegex(JournalIntegrityError, "invalid journal encoding"):
                journal.read_all()


if __name__ == "__main__":
    unittest.main()
