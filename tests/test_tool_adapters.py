import json
import subprocess

import pytest

from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.tool_adapters import (
    OUTPUT_SCHEMA,
    ToolAdapterSpec,
    execute_tool_adapter,
)


IMAGE = "registry.example/imia-tool@sha256:" + "b" * 64


def spec(**overrides):
    values = dict(
        action="EXPLORE",
        adapter_id="test.explorer",
        version="1.2.0",
        image=IMAGE,
        command=("python", "-m", "tool_worker"),
        timeout_seconds=2,
    )
    values.update(overrides)
    return ToolAdapterSpec(**values)


def runtime_mock(monkeypatch, *, stdout=None, return_code=0, timeout=False):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        if command[1:2] == ["version"]:
            return subprocess.CompletedProcess(command, 0, b"27.0", b"")
        if timeout:
            raise subprocess.TimeoutExpired(command, kwargs.get("timeout"), output=b"", stderr=b"")
        return subprocess.CompletedProcess(
            command, return_code,
            stdout if stdout is not None else json.dumps({
                "schema": OUTPUT_SCHEMA, "output": {"found": ["Q2"]},
            }).encode(),
            b"tool stderr",
        )

    monkeypatch.setattr("imia.tool_adapters._resolve_runtime", lambda _: "/usr/bin/docker")
    monkeypatch.setattr("imia.tool_adapters.platform.platform", lambda: "test-host")
    monkeypatch.setattr("imia.tool_adapters.subprocess.run", fake_run)
    return calls


def test_spec_requires_digest_pinned_image_and_allowlisted_permissions():
    assert spec().validate() == []
    assert spec(image="tool:latest").validate()
    assert spec(action=["EXPLORE"]).validate()
    assert spec(permissions=frozenset({"root"})).validate()
    assert spec(environment={"PATH": "/tmp"}).validate()
    assert spec(environment={"TOOL_TOKEN": "value"}).validate() == []


def test_container_tool_adapter_records_provenance_and_least_privilege(monkeypatch):
    calls = runtime_mock(monkeypatch)
    result = execute_tool_adapter(
        spec(environment={"TOOL_MODE": "test"}),
        {"question": "What is Q1?", "session_id": "s1"},
    )
    assert result.status == "COMPLETED"
    assert result.output == {"found": ["Q2"]}
    assert result.provenance["request_digest"]
    assert result.provenance["output_digest"]
    assert result.provenance["adapter_id"] == "test.explorer"
    assert result.provenance["adapter_version"] == "1.2.0"
    assert result.provenance["network_policy"] == "NONE"
    assert result.provenance["root_filesystem_read_only"] is True
    assert result.provenance["capabilities"] == "DROP_ALL"
    command = calls[1][0]
    for flag in ("--network=none", "--read-only", "--cap-drop=ALL",
                 "--security-opt=no-new-privileges", "--pids-limit",
                 "--memory", "--cpus", "--user", "--tmpfs"):
        assert flag in command
    assert "TOOL_MODE=test" in command
    assert "PATH=" not in " ".join(command)


def test_network_permission_is_explicit_and_changes_container_network_policy(monkeypatch):
    calls = runtime_mock(monkeypatch)
    result = execute_tool_adapter(
        spec(permissions=frozenset({"network"})),
        {"question": "Retrieve an approved external source"},
    )
    assert result.status == "COMPLETED"
    assert result.provenance["network_policy"] == "BRIDGE"
    assert "--network=bridge" in calls[1][0]


def test_timeout_is_a_retained_non_success_result(monkeypatch):
    runtime_mock(monkeypatch, timeout=True)
    result = execute_tool_adapter(spec(), {"question": "Slow task"})
    assert result.status == "TIMED_OUT"
    assert result.output is None
    assert result.provenance["output_digest"] is None


def test_nonzero_exit_and_invalid_output_are_not_accepted(monkeypatch):
    runtime_mock(monkeypatch, return_code=7)
    failed = execute_tool_adapter(spec(), {"question": "Failure"})
    assert failed.status == "NONZERO_EXIT"

    runtime_mock(monkeypatch, stdout=b"not-json")
    invalid = execute_tool_adapter(spec(), {"question": "Bad output"})
    assert invalid.status == "INVALID_OUTPUT"


def test_replay_compares_digest_without_claiming_independence(monkeypatch):
    first_calls = runtime_mock(monkeypatch)
    first = execute_tool_adapter(spec(), {"question": "Replay me"})
    expected = first.provenance["output_digest"]

    runtime_mock(monkeypatch)
    replay = execute_tool_adapter(
        spec(), {"question": "Replay me"}, replay_expected_digest=expected,
    )
    assert replay.status == "COMPLETED"
    assert replay.provenance["replay_comparison"] == "REPLAY_MATCH"
    assert replay.provenance["independent_reproduction"] is False


def test_orchestrator_enforces_network_approval_before_tool_runtime(monkeypatch):
    adapter = spec(permissions=frozenset({"network"}))
    monkeypatch.setattr(
        "imia.open_ended_research_orchestrator.execute_tool_adapter",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must be policy-blocked")),
    )
    engine = OpenEndedResearchOrchestrator({"EXPLORE": adapter}, total_budget=10)
    engine.create_session("network-gate", ["External source question"])
    result = engine.run("network-gate")
    assert result["results"] == []
    assert any(
        event["event_type"] == "ACTION_BLOCKED"
        and event["payload"]["decision"] == "APPROVAL_REQUIRED"
        for event in engine.sessions["network-gate"].events
    )
    assert result["audit_valid"]


def test_orchestrator_records_typed_adapter_provenance(monkeypatch):
    runtime_mock(monkeypatch)
    engine = OpenEndedResearchOrchestrator({"EXPLORE": spec()}, total_budget=10)
    engine.create_session("typed-run", ["A question"])
    result = engine.run("typed-run", max_cycles=1)
    assert result["results"]
    executed = next(
        event for event in engine.sessions["typed-run"].events
        if event["event_type"] == "ACTION_EXECUTED"
    )
    provenance = executed["payload"]["adapter_provenance"]
    assert provenance["adapter_id"] == "test.explorer"
    assert provenance["request_digest"]
    assert provenance["output_digest"]
    assert result["audit_valid"]
