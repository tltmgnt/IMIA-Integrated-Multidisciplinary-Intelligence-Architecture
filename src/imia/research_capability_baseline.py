"""Evaluate end-to-end research workflow coverage without overstating evidence.

The evaluator measures declared workflow execution and evidence coverage. It does
not infer missing stages, authenticate artifact origins, or establish scientific truth.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import re
from collections.abc import Mapping
from typing import Any

SCHEMA = "imia.research-capability-baseline.v1"
STAGES = (
    "problem_intake", "mathematical_representation", "tga_gap_analysis",
    "method_planning", "hypothesis_generation", "experiment_design",
    "experiment_execution", "result_analysis", "counterexample_search",
    "formal_verification", "independent_reproduction", "assurance_review",
    "research_dossier",
)
STAGE_STATUSES = {"PASSED", "FAILED", "BLOCKED", "NOT_RUN"}
EVIDENCE_KINDS = {
    "SOFTWARE_TEST", "COMPUTATIONAL_RESULT", "FORMAL_PROOF_ARTIFACT",
    "INDEPENDENT_COMPUTATIONAL_REPRODUCTION", "EMPIRICAL_REPLICATION",
    "HUMAN_REVIEW", "PROVENANCE_ATTESTATION",
}
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def evaluate_research_capability_baseline(record: Mapping[str, Any]) -> dict[str, Any]:
    """Evaluate a versioned stage ledger and return an integrity-fingerprinted report.

    A stage counts as PASSED only when it carries at least one evidence reference
    bound to the declared source commit. A reference is metadata, not authentication.
    """
    if not isinstance(record, Mapping):
        raise TypeError("record must be a mapping")

    errors: list[str] = []
    if record.get("schema") != SCHEMA:
        errors.append("BASELINE_SCHEMA_INVALID")
    for field in ("baseline_id", "objective", "started_at"):
        if not _is_text(record.get(field)):
            errors.append(f"{field.upper()}_MISSING_OR_INVALID")
    source_commit = record.get("source_commit")
    if not isinstance(source_commit, str) or not _COMMIT.fullmatch(source_commit):
        errors.append("SOURCE_COMMIT_INVALID")

    supplied = record.get("stages")
    if not isinstance(supplied, list):
        errors.append("STAGES_MUST_BE_A_LIST")
        supplied = []

    by_stage: dict[str, Mapping[str, Any]] = {}
    evidence_ids: set[str] = set()
    for index, item in enumerate(supplied):
        if not isinstance(item, Mapping):
            errors.append(f"STAGE_RECORD_{index}_INVALID")
            continue
        stage_id = item.get("stage_id")
        if stage_id not in STAGES:
            errors.append(f"UNKNOWN_STAGE:{stage_id}")
            continue
        if stage_id in by_stage:
            errors.append(f"DUPLICATE_STAGE:{stage_id}")
            continue
        by_stage[stage_id] = item
        status = item.get("status")
        if not isinstance(status, str) or status not in STAGE_STATUSES:
            errors.append(f"INVALID_STAGE_STATUS:{stage_id}")
        evidence = item.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append(f"INVALID_EVIDENCE_LIST:{stage_id}")
            continue
        for evidence_index, entry in enumerate(evidence):
            if not isinstance(entry, Mapping):
                errors.append(f"INVALID_EVIDENCE_ENTRY:{stage_id}:{evidence_index}")
                continue
            evidence_id = entry.get("evidence_id")
            kind = entry.get("kind")
            digest = entry.get("artifact_sha256")
            commit = entry.get("source_commit")
            if not _is_text(evidence_id):
                errors.append(f"EVIDENCE_ID_INVALID:{stage_id}:{evidence_index}")
            elif evidence_id in evidence_ids:
                errors.append(f"DUPLICATE_EVIDENCE_ID:{evidence_id}")
            else:
                evidence_ids.add(evidence_id)
            if not isinstance(kind, str) or kind not in EVIDENCE_KINDS:
                errors.append(f"EVIDENCE_KIND_INVALID:{stage_id}:{evidence_index}")
            if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
                errors.append(f"EVIDENCE_DIGEST_INVALID:{stage_id}:{evidence_index}")
            if commit != source_commit:
                errors.append(f"EVIDENCE_COMMIT_MISMATCH:{stage_id}:{evidence_index}")
        if status == "PASSED" and not evidence:
            errors.append(f"PASSED_STAGE_WITHOUT_EVIDENCE:{stage_id}")
        if isinstance(status, str) and status in {"FAILED", "BLOCKED"} and not _is_text(item.get("reason")):
            errors.append(f"STAGE_REASON_REQUIRED:{stage_id}")

    stage_results = []
    counts: Counter[str] = Counter()
    evidence_counts: Counter[str] = Counter()
    for stage_id in STAGES:
        item = by_stage.get(stage_id)
        if item is None:
            status = "NOT_RUN"
            evidence = []
            reason = "STAGE_RECORD_MISSING"
        else:
            status_value = item.get("status")
            status = status_value if isinstance(status_value, str) and status_value in STAGE_STATUSES else "BLOCKED"
            evidence = item.get("evidence", []) if isinstance(item.get("evidence", []), list) else []
            reason = item.get("reason")
        counts[status] += 1
        for entry in evidence:
            if isinstance(entry, Mapping) and isinstance(entry.get("kind"), str) and entry.get("kind") in EVIDENCE_KINDS:
                evidence_counts[entry["kind"]] += 1
        stage_results.append({
            "stage_id": stage_id, "status": status,
            "evidence_count": len(evidence), "reason": reason,
        })

    passed = counts["PASSED"]
    report = {
        "schema": "imia.research-capability-baseline-report.v1",
        "baseline_id": record.get("baseline_id"),
        "source_commit": source_commit,
        "stage_order": list(STAGES),
        "stage_results": stage_results,
        "stage_counts": {status: counts[status] for status in sorted(STAGE_STATUSES)},
        "evidence_counts": {kind: evidence_counts[kind] for kind in sorted(EVIDENCE_KINDS)},
        "coverage_ratio": round(len(by_stage) / len(STAGES), 6),
        "execution_completion_ratio": round(passed / len(STAGES), 6),
        "validation_errors": sorted(set(errors)),
        "status": (
            "BASELINE_INVALID" if errors
            else "BASELINE_WORKFLOW_COMPLETE" if passed == len(STAGES)
            else "BASELINE_INCOMPLETE"
        ),
        "scientific_acceptance": "NOT_ESTABLISHED",
        "interpretation": {
            "software_tests_are_not_mathematical_proofs": True,
            "computational_reproduction_is_not_empirical_replication": True,
            "evidence_references_are_not_authenticated_by_this_evaluator": True,
            "workflow_completion_does_not_establish_claim_truth": True,
        },
    }
    report["report_sha256"] = sha256(_canonical(report)).hexdigest()
    return report


def verify_baseline_report_fingerprint(report: Mapping[str, Any]) -> bool:
    """Check report integrity only; this does not authenticate its producer."""
    if not isinstance(report, Mapping):
        return False
    item = dict(report)
    supplied = item.pop("report_sha256", None)
    if not isinstance(supplied, str) or not _HEX64.fullmatch(supplied):
        return False
    try:
        return supplied == sha256(_canonical(item)).hexdigest()
    except (TypeError, ValueError):
        return False
