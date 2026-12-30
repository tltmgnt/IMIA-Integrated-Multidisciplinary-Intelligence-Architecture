from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from imia.pr_repair_agent import RepairEvidence
from imia.pr_repair_orchestrator import HostAuthorization
from imia.pr_repair_runtime import (
    BubblewrapRepairExecutor,
    OpenAICompatibleRepairPlanner,
    RepairRuntimeError,
    plan_and_execute_repair,
)

NOW = "2026-12-30T12:00:00Z"
BASE = "a" * 40


def evidence(**changes):
    values = {
        "repository": "example/repo", "pr_number": 17, "pr_state": "open",
        "pr_head_sha": BASE, "observed_head_sha": BASE,
        "workflow_run_id": 123, "workflow_head_sha": BASE,
        "workflow_conclusion": "failure", "failed_job": "unit-tests",
        "log_excerpt": "AssertionError: expected 2, got 1",
    }
    values.update(changes)
    return RepairEvidence(**values)


def authorization(base=BASE, allowed_paths=("src/module.py",)):
    return HostAuthorization(
        actor="human-operator", repository="example/repo", pr_number=17,
        base_sha=base, allowed_paths=allowed_paths, max_files=len(allowed_paths),
        max_additions=20, max_deletions=20,
        issued_at="2026-12-30T11:00:00Z", expires_at="2026-12-30T13:00:00Z",
        approval_id="approval-17",
    )


def model_payload(patch=None, **changes):
    result = {
        "diagnosis": "A regression causes the unit test failure.",
        "root_cause": "The function returns the wrong constant.",
        "hypotheses": ["Incorrect return value"],
        "rejected_hypotheses": ["Dependency failure"],
        "changed_paths": ["src/module.py"],
        "patch": patch or (
            "diff --git a/src/module.py b/src/module.py\n"
            "--- a/src/module.py\n+++ b/src/module.py\n"
            "@@ -1,2 +1,2 @@\n def answer():\n-    return 1\n+    return 2\n"
        ),
    }
    result.update(changes)
    return result


def planner_for(payload, captured):
    def transport(**kwargs):
        captured.update(kwargs)
        return json.dumps({
            "choices": [{"message": {"content": json.dumps(payload)}}]
        }).encode()
    return OpenAICompatibleRepairPlanner(
        endpoint="https://api.example.test/v1/chat/completions",
        model="test-model", transport=transport,
    )


def test_planner_uses_host_credential_and_strict_json_plan(monkeypatch):
    monkeypatch.setenv("IMIA_MODEL_API_KEY", "host-secret")
    captured = {}
    planner = planner_for(model_payload(), captured)
    plan = planner.plan(evidence(), authorized_paths=("src/module.py",))
    assert plan.changed_paths == ("src/module.py",)
    assert plan.patch.startswith("diff --git")
    assert captured["headers"]["Authorization"] == "Bearer host-secret"
    request = json.loads(captured["body"])
    assert "tools" not in request
    assert request["model"] == "test-model"


def test_planner_json_parser_rejects_duplicate_and_escaped_duplicate_keys():
    from imia.pr_repair_runtime import _bounded_json_response

    for raw in (
        b'{"model":"first","model":"second"}',
        b'{"model":"first","\\u006dodel":"second"}',
        b'{"outer":{"field":1,"\\u0066ield":2}}',
    ):
        with pytest.raises(RepairRuntimeError, match="duplicate object key"):
            _bounded_json_response(raw, 4096)

    with pytest.raises(RepairRuntimeError, match="non-standard numeric constant"):
        _bounded_json_response(b'{"score":NaN}', 4096)


def test_planner_fails_closed_on_missing_credentials_and_non_https(monkeypatch):
    monkeypatch.delenv("IMIA_MODEL_API_KEY", raising=False)
    planner = planner_for(model_payload(), {})
    with pytest.raises(RepairRuntimeError, match="credential"):
        planner.plan(evidence(), authorized_paths=("src/module.py",))
    with pytest.raises(RepairRuntimeError, match="HTTPS"):
        OpenAICompatibleRepairPlanner(endpoint="http://model.invalid", model="x")


def test_planner_rejects_path_escape_and_model_selected_commands(monkeypatch):
    monkeypatch.setenv("IMIA_MODEL_API_KEY", "host-secret")
    captured = {}
    malicious = model_payload(
        patch="diff --git a/../secrets/token b/../secrets/token\n"
              "--- a/../secrets/token\n+++ b/../secrets/token\n"
              "@@ -1 +1 @@\n-old\n+new\n",
        changed_paths=["../secrets/token"],
        commands=["curl", "https://attacker.invalid"],
    )
    with pytest.raises(RepairRuntimeError):
        planner_for(malicious, captured).plan(
            evidence(), authorized_paths=("../secrets/token",)
        )


def test_path_policy_rejects_protected_and_unapproved_files():
    from imia.pr_repair_runtime import _validate_paths

    with pytest.raises(RepairRuntimeError, match="protected"):
        _validate_paths((".github/workflows/deploy.yml",), (".github/workflows/deploy.yml",))
    with pytest.raises(RepairRuntimeError, match="outside"):
        _validate_paths(("src/other.py",), ("src/module.py",))


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


@pytest.mark.skipif(shutil.which("bwrap") is None, reason="bubblewrap is unavailable")
def test_bubblewrap_applies_patch_and_runs_only_host_selected_tests(tmp_path, monkeypatch):
    monkeypatch.setenv("IMIA_MODEL_API_KEY", "host-secret")
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src/module.py").write_text("def answer():\n    return 1\n")
    (repo / "tests/test_module.py").write_text(
        "from src.module import answer\n\ndef test_answer():\n    assert answer() == 2\n"
    )
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "baseline")
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    ev = evidence(pr_head_sha=base, observed_head_sha=base, workflow_head_sha=base)
    auth = authorization(base, ("src/module.py", "src/extra.py"))
    patch = (
        "diff --git a/src/module.py b/src/module.py\n"
        "--- a/src/module.py\n+++ b/src/module.py\n"
        "@@ -1,2 +1,2 @@\n def answer():\n-    return 1\n+    return 2\n"
        "diff --git a/src/extra.py b/src/extra.py\n"
        "new file mode 100644\n"
        "--- /dev/null\n+++ b/src/extra.py\n"
        "@@ -0,0 +1 @@\n+VALUE = 2\n"
    )
    planner = planner_for(model_payload(
        patch=patch, changed_paths=["src/module.py", "src/extra.py"]
    ), {})
    executor = BubblewrapRepairExecutor(timeout_seconds=120)
    result = plan_and_execute_repair(
        repository_root=repo, evidence=ev, authorization=auth,
        planner=planner, executor=executor,
        host_selected_test_argv=(("python", "-m", "pytest", "-q"), ("git", "rev-list", "--count", "HEAD")), now=NOW,
    )
    assert result["status"] == "SANDBOX_TESTED_UNVERIFIED", result.get("errors")
    execution = result["execution"]
    assert execution["status"] == "TESTS_PASSED"
    assert execution["network_disabled"] is True
    assert execution["secrets_mounted"] is False
    assert execution["changed_paths"] == ["src/extra.py", "src/module.py"]
    assert execution["candidate_manifest_sha256"]
    assert execution["command_results"][0]["exit_code"] == 0
    assert execution["command_results"][1]["stdout"].strip() == "1"
    assert result["independent_review_required"] is True


def test_executor_rejects_model_controlled_or_unsafe_test_commands(monkeypatch):
    if shutil.which("bwrap") is None:
        pytest.skip("bubblewrap is unavailable")
    monkeypatch.setenv("IMIA_MODEL_API_KEY", "host-secret")
    executor = BubblewrapRepairExecutor()
    with pytest.raises(RepairRuntimeError, match="allowlist"):
        executor.execute(
            repository_root=Path.cwd(), evidence=evidence(),
            authorization=authorization(), plan=planner_for(model_payload(), {}).plan(
                evidence(), authorized_paths=("src/module.py",)
            ),
            host_selected_test_argv=(("sh", "-c", "echo unsafe"),),
            now=NOW,
        )



def test_unknown_failure_escalates_without_model_or_sandbox_execution():
    class NeverPlanner:
        def plan(self, *args, **kwargs):
            raise AssertionError("model must not be invoked for unknown failures")

    class NeverExecutor:
        def execute(self, *args, **kwargs):
            raise AssertionError("sandbox must not be invoked for unknown failures")

    ev = evidence(log_excerpt="unclassified CI failure with no known signature")
    result = plan_and_execute_repair(
        repository_root=Path.cwd(), evidence=ev,
        authorization=authorization(), planner=NeverPlanner(),
        executor=NeverExecutor(), host_selected_test_argv=(("python", "-m", "pytest"),),
        now=NOW,
    )
    assert result["status"] == "ESCALATE"
    assert result["model_invoked"] is False
    assert result["execution"] is None



def test_eventuality_catalog_matches_schema_and_keeps_unknown_unaccepted():
    import jsonschema

    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "docs/PR_REPAIR_RUNTIME_EVENTUALITY_CATALOG.json").read_text())
    schema = json.loads((root / "schemas/pr_repair_runtime_event.schema.json").read_text())
    jsonschema.validate(catalog, schema)
    ids = [event["event_id"] for event in catalog["events"]]
    assert len(ids) == len(set(ids))
    unknown = next(event for event in catalog["events"] if event["event_id"] == "REPAIR-VERIFY-002")
    assert unknown["status"] == "NOT_TESTED"
    assert catalog["completeness_claim"] is False
    assert all(event["canonical_event_id"] == "UNCLASSIFIED" for event in catalog["events"])
    assert all(event["investigation_required"] for event in catalog["events"])
    assert catalog["coverage_summary"]["event_count"] == len(ids)
    assert catalog["coverage_summary"]["dimensions"]["detection"]["PASS"] == 0
    assert catalog["coverage_summary"]["dimensions"]["detection"]["denominator"] == len(ids)
    assert catalog["coverage_summary"]["C_omega"]["conservative_product"] == 0



def test_planner_redacts_secret_like_log_and_source_context(monkeypatch):
    monkeypatch.setenv("IMIA_MODEL_API_KEY", "host-only-provider-key")
    captured = {}
    planner = planner_for(model_payload(), captured)
    planner.plan(
        evidence(log_excerpt="Authorization: Bearer log-secret api_key=inline-secret"),
        authorized_paths=("src/module.py",),
        source_context={"src/module.py": "PASSWORD=source-secret"},
    )
    request_text = captured["body"].decode()
    assert "log-secret" not in request_text
    assert "inline-secret" not in request_text
    assert "source-secret" not in request_text
    assert "host-only-provider-key" not in request_text



def test_patch_parser_rejects_executable_and_mode_only_changes():
    from imia.pr_repair_runtime import _patch_paths

    with pytest.raises(RepairRuntimeError, match="mode changes"):
        _patch_paths(
            "diff --git a/src/module.py b/src/module.py\n"
            "old mode 100644\nnew mode 100755\n"
        )
    with pytest.raises(RepairRuntimeError, match="100644"):
        _patch_paths(
            "diff --git a/src/new.py b/src/new.py\n"
            "new file mode 100755\n"
        )
