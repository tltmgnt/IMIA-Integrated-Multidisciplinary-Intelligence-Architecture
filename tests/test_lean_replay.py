import unittest
from unittest.mock import patch
from imia.lean_runner import LeanRun, digest, lean_source
from imia.lean_integrity import audit_command
from imia.lean_replay import assess_replay


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.t = b"theorem demo : True := "
        self.c = b"by trivial" + audit_command("demo")
        self.record = LeanRun(digest(lean_source(self.t, self.c)), digest(self.c),
            digest(self.t), 0, "'demo' does not depend on any axioms\n", "", False)
        self.args = dict(theorem=self.t, candidate=self.c, result=self.record.result_bytes(),
            theorem_name="demo", reviewed_binding=("demo", digest(self.t), digest(self.c)),
            allowed_axioms=frozenset(), executable="trusted-lean")

    @patch("imia.lean_replay.run_lean")
    def test_matching_replay(self, replay):
        replay.return_value = self.record
        result = assess_replay(self.record, **self.args)
        self.assertTrue(result.accepted)
        self.assertEqual(result.proof_validity, "NOT_ASSESSED")
        replay.assert_called_once()

    @patch("imia.lean_replay.run_lean")
    def test_wrong_identity_never_replays(self, replay):
        self.args["reviewed_binding"] = ("other", digest(self.t), digest(self.c))
        self.assertFalse(assess_replay(self.record, **self.args).accepted)
        replay.assert_not_called()

    @patch("imia.lean_replay.run_lean")
    def test_altered_artifact(self, replay):
        self.args["candidate"] += b" "
        self.assertFalse(assess_replay(self.record, **self.args).accepted)
        replay.assert_not_called()

    @patch("imia.lean_replay.run_lean")
    def test_replay_mismatch(self, replay):
        replay.return_value = LeanRun(self.record.source_sha256, self.record.candidate_sha256,
            self.record.theorem_sha256, 1, "", "failure", False)
        self.assertFalse(assess_replay(self.record, **self.args).accepted)

    @patch("imia.lean_replay.run_lean")
    def test_unavailable_executable(self, replay):
        replay.side_effect = OSError("not available")
        self.assertFalse(assess_replay(self.record, **self.args).accepted)
