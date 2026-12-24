"""Tests for coordinator-side multi-host orchestration."""
import hashlib
import unittest
from unittest.mock import patch
from imia import host_orchestrator as orchestrator

class FakeTrustStore:
    def __init__(self): self.calls = 0
    def validate_and_consume(self, *args, **kwargs):
        self.calls += 1
        return {"status": "HOST_ATTESTATION_VALID", "nonce_consumed_persistently": True}

class HostOrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.workload = {"run_id":"run-1","receipt_digest":"a"*64,
            "source_digest":"b"*64,"dependency_digest":"c"*64,"image_digest":"d"*64}
        self.trust = FakeTrustStore()
        self.host = {"host_id":"host-a","runner_id":"runner-a","trust_store":self.trust}
    def _challenge(self, **kwargs): return {"challenge_id":"challenge-1",**kwargs["expected"]}
    def _response(self, host, challenge):
        receipt = {"run_id":"run-1","exit_code":0,"outcome":"SUCCESS"}
        digest = "e" * 64  # Matches the canonical digest stubbed by acceptance-path tests.
        return {"status":"HOST_RESPONSE_READY",
            "attestation":{"execution_receipt_digest":digest},
            "execution_receipt":receipt,
            "execution_summary":{"execution_receipt_digest":digest,"exit_code":0,"outcome":"SUCCESS"}}

    @patch.object(orchestrator,"validate_challenge_response")
    @patch.object(orchestrator,"_receipt_digest")
    @patch.object(orchestrator,"issue_host_challenge")
    def test_accepts_host_and_records_nonce(self, issue, digest, validate):
        issue.side_effect=self._challenge
        digest.return_value="e"*64
        validate.return_value={"status":"HOST_ATTESTATION_VALID","nonce_consumed_persistently":True}
        result=orchestrator.coordinate_verifier_hosts(coordinator_private_key=b"x"*32,
            coordinator_public_key=b"y"*32,workload=self.workload,hosts=[self.host],dispatch=self._response)
        self.assertEqual(result["status"],"ALL_HOSTS_ACCEPTED")
        self.assertEqual(result["accepted_host_count"],1)
        self.assertTrue(result["hosts"][0]["nonce_consumed_persistently"])
        self.assertFalse(result["theorem_verified"])
        validate.assert_called_once()

    @patch.object(orchestrator,"validate_challenge_response")
    @patch.object(orchestrator,"_receipt_digest")
    @patch.object(orchestrator,"issue_host_challenge")
    def test_digest_mismatch_blocks_before_nonce_use(self, issue, digest, validate):
        issue.side_effect=self._challenge
        digest.return_value="f"*64
        result=orchestrator.coordinate_verifier_hosts(coordinator_private_key=b"x"*32,
            coordinator_public_key=b"y"*32,workload=self.workload,hosts=[self.host],dispatch=self._response)
        self.assertEqual(result["status"],"BLOCKED")
        validate.assert_not_called()

    def test_duplicate_host_ids_rejected(self):
        duplicate={**self.host,"runner_id":"runner-b"}
        with self.assertRaises(orchestrator.HostOrchestrationError):
            orchestrator.coordinate_verifier_hosts(coordinator_private_key=b"x"*32,
                coordinator_public_key=b"y"*32,workload=self.workload,
                hosts=[self.host,duplicate],dispatch=self._response)

    @patch.object(orchestrator,"validate_challenge_response")
    @patch.object(orchestrator,"_receipt_digest",return_value="e"*64)
    @patch.object(orchestrator,"issue_host_challenge")
    def test_dispatch_failure_does_not_stop_other_hosts(self, issue, digest, validate):
        issue.side_effect=self._challenge
        validate.return_value={"status":"HOST_ATTESTATION_VALID","nonce_consumed_persistently":True}
        good={**self.host,"host_id":"host-b","runner_id":"runner-b"}
        def dispatch(host, challenge):
            if host["host_id"]=="host-a": raise RuntimeError("transport unavailable")
            return self._response(host,challenge)
        result=orchestrator.coordinate_verifier_hosts(coordinator_private_key=b"x"*32,
            coordinator_public_key=b"y"*32,workload=self.workload,hosts=[self.host,good],dispatch=dispatch)
        self.assertEqual(result["status"],"PARTIAL")
        self.assertEqual(result["accepted_host_count"],1)
        self.assertIn("transport unavailable",result["hosts"][0]["errors"][0])

if __name__=="__main__": unittest.main()
