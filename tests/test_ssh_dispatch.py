"""Tests for pinned SSH verifier-host dispatch."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from imia.ssh_dispatch import SSHDispatchError, ssh_dispatch


class SSHDispatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.identity = Path(self.temp.name) / "id_ed25519"
        self.known = Path(self.temp.name) / "known_hosts"
        self.identity.write_text("test-key")
        self.known.write_text("host ssh-ed25519 AAAATEST")
        self.host = {
            "ssh_destination": "verifier@example.invalid",
            "identity_file": str(self.identity),
            "known_hosts_file": str(self.known),
            "remote_command": ["python", "-m", "imia.verifier_host_stdio"],
        }
        self.challenge = {"challenge_id": "c-1", "nonce": "n-1"}

    def test_uses_strict_host_key_and_local_command_and_parses_response(self):
        response = {"status": "HOST_RESPONSE_READY", "attestation": {}}
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, json.dumps(response), ""))
        result = ssh_dispatch(self.host, self.challenge, runner=runner)
        self.assertEqual(result, response)
        args, kwargs = runner.call_args
        argv = args[0]
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn(f"UserKnownHostsFile={self.known}", argv)
        self.assertIn("ForwardAgent=no", argv)
        self.assertEqual(argv[-2], "verifier@example.invalid")
        self.assertIn("python -m imia.verifier_host_stdio", argv[-1])
        self.assertEqual(json.loads(kwargs["input"])["challenge"], self.challenge)
        self.assertNotIn("shell", kwargs)

    def test_rejects_unpinned_host_or_missing_identity(self):
        bad = {**self.host, "known_hosts_file": str(Path(self.temp.name) / "missing")}
        with self.assertRaises(SSHDispatchError):
            ssh_dispatch(bad, self.challenge, runner=Mock())
        self.assertTrue(self.identity.exists())

    def test_nonzero_exit_is_blocked(self):
        runner = Mock(return_value=subprocess.CompletedProcess([], 255, "", "host key failure"))
        with self.assertRaisesRegex(SSHDispatchError, "failed with exit 255"):
            ssh_dispatch(self.host, self.challenge, runner=runner)

    def test_malformed_or_non_ready_response_is_blocked(self):
        for output in ("not-json", '{"status":"BLOCKED"}', "[]"):
            runner = Mock(return_value=subprocess.CompletedProcess([], 0, output, ""))
            with self.assertRaises(SSHDispatchError):
                ssh_dispatch(self.host, self.challenge, runner=runner)

    def test_timeout_is_not_automatically_retried(self):
        runner = Mock(side_effect=subprocess.TimeoutExpired("ssh", 2))
        with self.assertRaisesRegex(SSHDispatchError, "must not be retried"):
            ssh_dispatch(self.host, self.challenge, runner=runner)
        runner.assert_called_once()


if __name__ == "__main__":
    unittest.main()
