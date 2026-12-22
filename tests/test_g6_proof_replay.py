import unittest
from unittest.mock import patch
from imia.g6_candidate_execution import _digest, SCHEMA
from imia.g6_proof_replay import replay_candidate


def record(status="LEAN_ACCEPTED", name="T"):
    p = dict(schema=SCHEMA, candidate_id="c", specification_id="s",
             target_claim_id="claim", theorem_name=name, proposition="P",
             source_path="T.lean", source_sha256="a"*64, status=status,
             return_code=0 if status == "LEAN_ACCEPTED" else 1,
             tool_output={"axiom_report_line": "'T' depends on axioms: [propext]"},
             proof_registry_mutated=False, claim_promoted=False, proof_validity="NOT_ASSESSED")
    return {"payload": p, "sha256": _digest(p)}


class ReplayTests(unittest.TestCase):
    @patch("imia.g6_proof_replay.execute_candidate")
    def test_replay(self, run):
        run.return_value = record()
        result = replay_candidate(record(), "T.lean", project_dir=".", reviewed_specification={})
        self.assertTrue(result["replay_consistent"])
        self.assertFalse(result["claim_promoted"])
        run.assert_called_once()

    @patch("imia.g6_proof_replay.execute_candidate")
    def test_mismatch(self, run):
        run.return_value = record(name="Other")
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            replay_candidate(record(), "T.lean", project_dir=".", reviewed_specification={})

    @patch("imia.g6_proof_replay.execute_candidate")
    def test_failed_replay(self, run):
        run.return_value = record(status="LEAN_REJECTED")
        result = replay_candidate(record(), "T.lean", project_dir=".", reviewed_specification={})
        self.assertFalse(result["replay_consistent"])

    def test_corrupt_original(self):
        r = record()
        r["payload"]["proposition"] = "Q"
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            replay_candidate(r, "T.lean", project_dir=".", reviewed_specification={})

    def test_original_failure(self):
        with self.assertRaisesRegex(ValueError, "must be accepted"):
            replay_candidate(record(status="TIMEOUT"), "T.lean", project_dir=".", reviewed_specification={})
