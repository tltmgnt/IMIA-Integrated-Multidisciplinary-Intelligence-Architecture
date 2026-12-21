import pytest
from imia.agent_runtime import MockProvider
from imia.chat_provider import ChatProvider
from imia.research_execution import execute, benchmark


def test_execution_and_benchmark():
    result = execute(MockProvider(), "Why is 2 even?", "run-1")
    assert result["completed"]
    assert result["bundle"]["run_id"] == "run-1"
    assert all(e["to_state"] == "proposed" for e in result["bundle"]["events"])
    report = benchmark(MockProvider())
    assert report["completion_rate"] == 1
    assert report["replay_rate"] == 1


def test_failure_preserves_partial_result():
    class Failing(MockProvider):
        def generate(self, role, context):
            if role == "hypothesis":
                raise RuntimeError("failure")
            return super().generate(role, context)
    result = execute(Failing(), "Question", "run-2")
    assert not result["completed"]
    assert result["bundle"] is None
    assert len(result["run"]["proposals"]) == 3
    assert benchmark(Failing())["completion_rate"] == 0


def test_provider_requires_https():
    with pytest.raises(ValueError):
        ChatProvider("http://example.org", "model", "key")
