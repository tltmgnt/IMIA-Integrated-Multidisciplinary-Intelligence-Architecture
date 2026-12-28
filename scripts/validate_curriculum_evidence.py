#!/usr/bin/env python3
"""Validate IMIA curriculum evidence intake manifests without third-party dependencies."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
PARENT_STATES = {
    "FAILED",
    "CANCELLED",
    "WORKFLOW_SUCCEEDED_CHECKS_SCOPE_LIMITED",
    "INCONCLUSIVE",
    "NOT_APPLICABLE_OR_NOT_A_WORKFLOW_RUN_EVENT",
}
COLLECTION_STATES = {"COMPLETE", "PARTIAL", "NOT_APPLICABLE"}


def validate_manifest(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    def require(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)

    require(isinstance(data, dict), "manifest must be a JSON object")
    if not isinstance(data, dict):
        return errors

    required = {
        "schema_version", "record_type", "recorded_at_utc", "repository",
        "event", "workflow", "source", "pull_request_number",
        "completed_parent_workflow", "parent_evidence_collection",
        "environment", "intake_commands", "interpretation",
    }
    for key in sorted(required - data.keys()):
        errors.append(f"missing required field: {key}")

    require(data.get("schema_version") == "1.2.0", "schema_version must be 1.2.0")
    require(data.get("record_type") == "curriculum_evidence_intake",
            "record_type must be curriculum_evidence_intake")
    require(isinstance(data.get("repository"), str) and "/" in data["repository"],
            "repository must be owner/name")
    require(isinstance(data.get("event"), str) and bool(data["event"]),
            "event must be a non-empty string")

    workflow = data.get("workflow", {})
    require(isinstance(workflow, dict), "workflow must be an object")
    if isinstance(workflow, dict):
        for key in ("name", "ref", "workflow_definition_sha", "run_id", "run_attempt", "url"):
            require(key in workflow, f"workflow.{key} is required")
        require(isinstance(workflow.get("run_id"), int) and workflow["run_id"] > 0,
                "workflow.run_id must be a positive integer")
        require(isinstance(workflow.get("run_attempt"), int) and workflow["run_attempt"] > 0,
                "workflow.run_attempt must be a positive integer")

    source = data.get("source", {})
    require(isinstance(source, dict), "source must be an object")
    if isinstance(source, dict):
        require(bool(SHA_RE.fullmatch(str(source.get("commit_sha", "")))),
                "source.commit_sha must be a 40-character lowercase SHA-1")
        baseline = source.get("baseline_sha")
        require(baseline is None or bool(SHA_RE.fullmatch(str(baseline))),
                "source.baseline_sha must be null or a 40-character lowercase SHA-1")
        require(source.get("baseline_is_ancestor") in (True, False, None),
                "source.baseline_is_ancestor must be true, false, or null")
        require(isinstance(source.get("parents"), list), "source.parents must be an array")
        require(isinstance(source.get("changed_paths_in_target_commit"), list),
                "source.changed_paths_in_target_commit must be an array")
        pr_paths = source.get("changed_paths_from_base")
        require(pr_paths is None or isinstance(pr_paths, list),
                "source.changed_paths_from_base must be null or an array")
        if source.get("baseline_is_ancestor") is not True:
            require(pr_paths is None,
                    "non-ancestor or unknown baseline ancestry cannot claim a full diff")
        if source.get("baseline_is_ancestor") is True:
            require(isinstance(source.get("baseline_sha"), str),
                    "baseline ancestry cannot be true without a baseline SHA")

    parent = data.get("completed_parent_workflow", {})
    require(isinstance(parent, dict), "completed_parent_workflow must be an object")
    if isinstance(parent, dict):
        require(parent.get("classification") in PARENT_STATES,
                "completed_parent_workflow.classification is invalid")
        conclusion = parent.get("conclusion")
        classification = parent.get("classification")
        if conclusion in {"failure", "timed_out", "action_required", "startup_failure"}:
            require(classification == "FAILED",
                    "failed parent conclusion must be classified FAILED")
        elif conclusion == "cancelled":
            require(classification == "CANCELLED",
                    "cancelled parent conclusion must be classified CANCELLED")
        elif conclusion == "success":
            require(classification == "WORKFLOW_SUCCEEDED_CHECKS_SCOPE_LIMITED",
                    "successful parent conclusion must remain scope-limited")
        elif conclusion is None:
            require(classification == "NOT_APPLICABLE_OR_NOT_A_WORKFLOW_RUN_EVENT",
                    "missing parent conclusion must remain not-applicable")
        jobs = parent.get("jobs", [])
        require(isinstance(jobs, list), "completed_parent_workflow.jobs must be an array")
        for index, job in enumerate(jobs if isinstance(jobs, list) else []):
            require(isinstance(job, dict), f"parent job {index} must be an object")
            if isinstance(job, dict):
                require(isinstance(job.get("name"), str) and bool(job["name"]),
                        f"parent job {index} requires a name")
                require(isinstance(job.get("status"), str),
                        f"parent job {index} requires a status")
                require("conclusion" in job,
                        f"parent job {index} requires a conclusion field")
                require(job.get("conclusion") is None or isinstance(job.get("conclusion"), str),
                        f"parent job {index} conclusion must be string or null")

    collection = data.get("parent_evidence_collection", {})
    require(isinstance(collection, dict), "parent_evidence_collection must be an object")
    if isinstance(collection, dict):
        require(collection.get("status") in COLLECTION_STATES,
                "parent_evidence_collection.status is invalid")
        require(isinstance(collection.get("errors"), list),
                "parent_evidence_collection.errors must be an array")
        if collection.get("status") == "PARTIAL":
            require(bool(collection.get("errors")),
                    "PARTIAL parent evidence collection must explain its errors")
        if (collection.get("status") == "COMPLETE"
                and isinstance(parent, dict)
                and parent.get("run_id") is not None):
            require(bool(parent.get("jobs")),
                    "COMPLETE parent evidence collection must include job records")
        if isinstance(parent, dict) and parent.get("run_id") is not None:
            require(collection.get("status") != "NOT_APPLICABLE",
                    "parent workflow run cannot have NOT_APPLICABLE evidence collection")
        if isinstance(parent, dict) and parent.get("run_id") is None:
            require(collection.get("status") == "NOT_APPLICABLE",
                    "missing parent workflow run must have NOT_APPLICABLE evidence collection")

    require(isinstance(data.get("environment"), dict), "environment must be an object")
    commands = data.get("intake_commands")
    require(isinstance(commands, list) and bool(commands),
            "intake_commands must be a non-empty array")
    interpretation = data.get("interpretation", {})
    require(isinstance(interpretation, dict), "interpretation must be an object")
    if isinstance(interpretation, dict):
        require(interpretation.get("verification_status") == "NOT_ASSESSED_BY_THIS_INTAKE_WORKFLOW",
                "intake must not claim to assess verification")
        require(interpretation.get("claim_promotion") == "NOT_AUTHORIZED",
                "intake must not authorize claim promotion")
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_curriculum_evidence.py MANIFEST.json", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"invalid manifest: {exc}", file=sys.stderr)
        return 1
    errors = validate_manifest(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Valid IMIA curriculum evidence manifest: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
