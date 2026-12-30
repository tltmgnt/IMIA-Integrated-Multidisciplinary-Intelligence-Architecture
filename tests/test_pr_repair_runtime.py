import json
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from imia.pr_repair_agent import RepairAssessment, RepairEvidence
from imia.pr_repair_orchestrator import HostAuthorization
from imia.pr_repair_runtime import (
    AgenticRepairRuntime,
    BubblewrapSandboxExecutor,
    ModelBackedRepairPlanner,
    RepairRuntimeError,
)


SHA = "a" * 40
NOW = "2026-12-30T12:00:00Z"


class FakeTransport:
    def __init__(self, response):
        self.response = response
        self.messages = None

    def complete(self, messages):
        self.messages = messages
        return self.response


def evidence(**changes):
    values = {
        "repository": "org/repo", "pr_number": 1189, "pr_state": "open",
        "pr_head_sha": SHA, "observed_head_sha": SHA, "workflow_run_id": 42,
        "workflow_head_sha": SHA, "workflow_conclusion": "failure",
        "failed_job": "unit", "log_excerpt": "assertionerror: expected contract",
    }
    values.update(changes)
    return RepairEvidence(**values)


def assessment():
    return RepairAssessment(
        "PATCH_PLAN", "BOUNDED_REPAIR", "ASSERTION_FAILURE", "known test mismatch",
        ("src/repair.py",), ("targeted test", "full suite"), (),
    )


def authorization(**changes):
    values = {
        "actor": "human", "repository": "org/repo", "pr_number": 1189, "base_sha": SHA,
        "allowed_paths": ("src/repair.py",), "max_files": 1, "max_additions": 100,
        "max_deletions": 100, "issued_at": "2026-12-30T11:00:00Z",
        "expires_at": "2026-12-30T13:00:00Z", "approval_id": "approval-1",
    }
    values.update(changes)
    return HostAuthorization(**values)


def model_response(path="src/repair.py"):
    return json.dumps({
        "summary": "Correct the diagnosed contract mismatch.",
        "hypotheses": ["The handler diagnostic does not match its test contract."],
        "files": [{"path": path, "content": "VALUE = 2\n", "rationale": "Align output with contract."}],
        "risks": ["Confirm downstream callers rely on the diagnostic."],
    })


def make_git_workspace(tmp_path):
    root = tmp_path / "worktree"
    (root / "src").mkdir(parents=True)
    (root / "src" / "repair.py").write_text("VALUE = 1\n")
    subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-m", "base"], check=True, capture_output=True)
    sha = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                         check=True, capture_output=True, text=True).stdout.strip()
    return root, sha


def planner(response=None):
    transport = FakeTransport(response or model_response())
    return ModelBackedRepairPlanner(transport), transport


def test_model_planner_returns_schema_checked_allowlisted_patch():
    instance, transport = planner()
    plan = instance.plan(evidence(), assessment(), authorization(), source_context="source")
    assert plan.files[0].path == "src/repair.py"
    assert "allowed_paths" in transport.messages[1]["content"]


def test_model_planner_rejects_path_outside_controller_and_host_scope():
    instance, _ = planner(model_response("../secrets/token"))
    with pytest.raises(RepairRuntimeError, match="unauthorized"):
        instance.plan(evidence(), assessment(), authorization(), source_context="source")


def test_model_planner_rejects_invalid_json():
    instance, _ = planner("not-json")
    with pytest.raises(RepairRuntimeError, match="schema"):
        instance.plan(evidence(), assessment(), authorization(), source_context="source")


def test_agentic_runtime_uses_controller_and_blocks_unknown_failure_before_model():
    instance, transport = planner()
    class NeverExecute:
        def execute(self, **kwargs):
            raise AssertionError("executor must not run for an escalated diagnosis")
    runtime = AgenticRepairRuntime(instance, NeverExecute())
    with pytest.raises(RepairRuntimeError, match="controller disposition ESCALATE"):
        runtime.repair(
            evidence=evidence(log_excerpt="unknown failure signature"),
            authorization=authorization(), source_context="source", workspace=".",
            test_argv=("python", "-m", "pytest"), worker_id="worker", now=NOW,
        )
    assert transport.messages is None


def test_model_planner_rejects_wrong_field_types():
    instance, _ = planner(json.dumps({
        "summary": 7, "hypotheses": [], "files": [], "risks": [],
    }))
    with pytest.raises(RepairRuntimeError, match="schema"):
        instance.plan(evidence(), assessment(), authorization(), source_context="source")


def test_model_planner_requires_controller_patch_plan():
    instance, _ = planner()
    blocked = RepairAssessment("BLOCK", "EVIDENCE_GATE", None, None, (), (), ("stale",))
    with pytest.raises(RepairRuntimeError, match="controller"):
        instance.plan(evidence(), blocked, authorization(), source_context="source")


def test_sandbox_refuses_when_bubblewrap_missing_and_does_not_apply_patch(tmp_path):
    root, base = make_git_workspace(tmp_path)
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(authorization_verifier=lambda _: True, target_head_verifier=lambda *_: True)
    with patch("imia.pr_repair_runtime.shutil.which", return_value=None), pytest.raises(
        RepairRuntimeError, match="refusing unsandboxed"
    ):
            executor.execute(workspace=root, plan=plan, authorization=authorization(base_sha=base),
                             repository="org/repo", pr_number=1189, base_sha=base,
                             worker_id="worker", test_argv=("python", "-m", "pytest"), now=NOW)
    assert (root / "src" / "repair.py").read_text() == "VALUE = 1\n"


def test_sandbox_requires_trusted_host_authorization(tmp_path):
    root, base = make_git_workspace(tmp_path)
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(authorization_verifier=lambda _: False, target_head_verifier=lambda *_: True)
    with pytest.raises(RepairRuntimeError, match="authorization"):
        executor.execute(workspace=root, plan=plan, authorization=authorization(base_sha=base),
                         repository="org/repo", pr_number=1189, base_sha=base,
                         worker_id="worker", test_argv=("python", "-m", "pytest"), now=NOW)


def test_sandbox_applies_only_authorized_patch_and_runs_in_bubblewrap(tmp_path):
    root, base = make_git_workspace(tmp_path)
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(
        authorization_verifier=lambda _: True, target_head_verifier=lambda *_: True,
        read_only_roots=("/usr",),
    )
    real_run = subprocess.run
    observed = {}

    def run(args, **kwargs):
        if args[0] == "/usr/bin/bwrap":
            observed["args"] = args
            observed["env"] = kwargs["env"]
            return SimpleNamespace(returncode=0, stdout="tests passed", stderr="")
        return real_run(args, **kwargs)

    with patch("imia.pr_repair_runtime.shutil.which", return_value="/usr/bin/bwrap"), \
         patch("imia.pr_repair_runtime.subprocess.run", side_effect=run):
        result = executor.execute(
            workspace=root, plan=plan, authorization=authorization(base_sha=base),
            repository="org/repo", pr_number=1189, base_sha=base, worker_id="worker",
            test_argv=("python", "-m", "pytest", "tests/test_repair.py"), now=NOW,
        )
    assert result.return_code == 0
    assert result.network_disabled is True and result.secrets_mounted is False
    assert "--unshare-all" in observed["args"]
    assert "--tmpfs" in observed["args"]
    assert "OPENAI_API_KEY" not in observed["env"]
    assert (root / "src" / "repair.py").read_text() == "VALUE = 2\n"
    assert len(result.patch_sha256) == 64


def test_sandbox_timeout_rolls_back_disposable_workspace(tmp_path):
    root, base = make_git_workspace(tmp_path)
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(
        authorization_verifier=lambda _: True, target_head_verifier=lambda *_: True,
        read_only_roots=("/usr",),
    )
    real_run = subprocess.run

    def timeout_only_bwrap(args, **kwargs):
        if args and args[0] == "/usr/bin/bwrap":
            raise subprocess.TimeoutExpired("bwrap", 1)
        return real_run(args, **kwargs)

    with (
        patch("imia.pr_repair_runtime.shutil.which", return_value="/usr/bin/bwrap"),
        patch("imia.pr_repair_runtime.subprocess.run", side_effect=timeout_only_bwrap),
        pytest.raises(RepairRuntimeError, match="timed out"),
    ):
        executor.execute(
            workspace=root, plan=plan, authorization=authorization(base_sha=base),
            repository="org/repo", pr_number=1189, base_sha=base, worker_id="worker",
            test_argv=("python", "-m", "pytest"), now=NOW,
        )
    assert (root / "src" / "repair.py").read_text() == "VALUE = 1\\n"


def test_sandbox_rechecks_live_pr_head_after_model_planning(tmp_path):
    root, base = make_git_workspace(tmp_path)
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(
        authorization_verifier=lambda _: True, target_head_verifier=lambda *_: False,
    )
    with (
        patch("imia.pr_repair_runtime.shutil.which", return_value="/usr/bin/bwrap"),
        pytest.raises(RepairRuntimeError, match="live PR state/head"),
    ):
        executor.execute(workspace=root, plan=plan, authorization=authorization(base_sha=base),
                         repository="org/repo", pr_number=1189, base_sha=base,
                         worker_id="worker", test_argv=("python", "-m", "pytest"), now=NOW)
    assert (root / "src" / "repair.py").read_text() == "VALUE = 1\n"


def test_sandbox_rejects_dirty_or_wrong_head_checkout(tmp_path):
    root, base = make_git_workspace(tmp_path)
    (root / "src" / "repair.py").write_text("dirty\n")
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(authorization_verifier=lambda _: True, target_head_verifier=lambda *_: True)
    with patch("imia.pr_repair_runtime.shutil.which", return_value="/usr/bin/bwrap"), pytest.raises(
        RepairRuntimeError, match="clean"
    ):
            executor.execute(workspace=root, plan=plan, authorization=authorization(base_sha=base),
                             repository="org/repo", pr_number=1189, base_sha=base,
                             worker_id="worker", test_argv=("python", "-m", "pytest"), now=NOW)


def test_sandbox_never_accepts_model_selected_test_commands(tmp_path):
    root, base = make_git_workspace(tmp_path)
    instance, _ = planner()
    plan = instance.plan(evidence(pr_head_sha=base, observed_head_sha=base,
                                  workflow_head_sha=base), assessment(), authorization(base_sha=base),
                         source_context="source")
    executor = BubblewrapSandboxExecutor(authorization_verifier=lambda _: True, target_head_verifier=lambda *_: True)
    with patch("imia.pr_repair_runtime.shutil.which", return_value="/usr/bin/bwrap"), pytest.raises(
        RepairRuntimeError, match="host-selected"
    ):
            executor.execute(workspace=root, plan=plan, authorization=authorization(base_sha=base),
                             repository="org/repo", pr_number=1189, base_sha=base,
                             worker_id="worker", test_argv=(), now=NOW)


def test_model_cannot_expand_host_authorized_file_count(tmp_path):
    instance, _ = planner(json.dumps({
        "summary": "two files", "hypotheses": [],
        "files": [
            {"path": "src/repair.py", "content": "a", "rationale": "one"},
            {"path": "src/repair.py", "content": "b", "rationale": "duplicate"},
        ], "risks": [],
    }))
    with pytest.raises(RepairRuntimeError, match="duplicate"):
        instance.plan(evidence(), assessment(), authorization(), source_context="source")
