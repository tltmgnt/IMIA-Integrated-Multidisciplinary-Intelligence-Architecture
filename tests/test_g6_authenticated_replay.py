from unittest.mock import patch
import pytest
from imia.g6_authenticated_replay import execution_binding, evaluate_authenticated_replay


def args():
    return dict(source_digest="a"*64, project_digest="b"*64,
                toolchain_digest="c"*64, manifest_digest="d"*64)


def test_source_mismatch_rejected():
    record = {"payload": {"source_sha256": "e"*64}}
    with patch("imia.g6_authenticated_replay.replay_capture", return_value={"accepted": True}), \
         patch("imia.g6_authenticated_replay.bind_candidate", return_value={"sha256": "f"*64}):
        with pytest.raises(ValueError, match="source mismatch"):
            execution_binding({}, record, {}, **args())


def test_replay_failure_rejected():
    with patch("imia.g6_authenticated_replay.replay_capture", return_value={"accepted": False}):
        with pytest.raises(ValueError, match="artifact replay"):
            execution_binding({}, {}, {}, **args())


def test_binding_and_authentication_failure():
    record = {"sha256": "e"*64, "payload": {"source_sha256": "a"*64}}
    binding = {"sha256": "f"*64, "payload": {"candidate_id": "c1", "root": "t"}}
    with patch("imia.g6_authenticated_replay.replay_capture", return_value={"accepted": True}), \
         patch("imia.g6_authenticated_replay.bind_candidate", return_value=binding), \
         patch("imia.g6_authenticated_replay.evaluate_attestation", return_value=("authentication failed",)) as verify:
        result = evaluate_authenticated_replay({}, record, {}, None, b"bad",
            **args(), authenticate=None, policy=None, candidate_digest="e"*64,
            theorem_digest="1"*64, producer_environment="env")
        assert not result["accepted"]
        assert result["proof_validity"] == "NOT_ASSESSED"
        assert verify.call_args.kwargs["expected_result_digest"] == result["binding_sha256"]


def test_cross_candidate_rejected():
    record = {"sha256": "e"*64, "payload": {"source_sha256": "a"*64}}
    binding = {"sha256": "f"*64, "payload": {"candidate_id": "c1", "root": "t"}}
    with patch("imia.g6_authenticated_replay.replay_capture", return_value={"accepted": True}), \
         patch("imia.g6_authenticated_replay.bind_candidate", return_value=binding), \
         patch("imia.g6_authenticated_replay.evaluate_attestation") as verify:
        result = evaluate_authenticated_replay({}, record, {}, None, b"bad",
            **args(), authenticate=None, policy=None, candidate_digest="0"*64,
            theorem_digest="1"*64, producer_environment="env")
        assert not result["accepted"]
        verify.assert_not_called()
