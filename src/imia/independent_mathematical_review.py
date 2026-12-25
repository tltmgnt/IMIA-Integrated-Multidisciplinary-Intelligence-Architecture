"""Fail-closed independent mathematical review records; never certify truth."""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

_SCHEMA = "imia.independent-mathematical-review.v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")
_DECISIONS = {"ACCEPTED", "REJECTED", "FURTHER_TESTING"}


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _digest(value: Any, field: str) -> str:
    value = _text(value, field)
    if not _HEX.fullmatch(value):
        raise ValueError(f"{field} must be a lowercase SHA-256 digest")
    return value


def _hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def assess_independent_mathematical_review(
    review: Mapping[str, Any], *, expected_claim_id: str,
    expected_statement_sha256: str, expected_source_commit: str, author: str,
) -> dict[str, Any]:
    """Check claim binding and declared review controls, not identity or truth."""
    if not isinstance(review, Mapping):
        raise TypeError("review must be a mapping")
    expected_claim_id = _text(expected_claim_id, "expected_claim_id")
    expected_statement_sha256 = _digest(expected_statement_sha256, "expected_statement_sha256")
    expected_source_commit = _text(expected_source_commit, "expected_source_commit")
    author = _text(author, "author")
    item = dict(review)
    if item.get("schema") != _SCHEMA:
        raise ValueError(f"schema must equal {_SCHEMA}")
    blockers = []
    claim_id = _text(item.get("claim_id"), "claim_id")
    statement = _digest(item.get("statement_sha256"), "statement_sha256")
    commit = _text(item.get("source_commit"), "source_commit")
    reviewer = item.get("reviewer")
    if not isinstance(reviewer, Mapping):
        raise TypeError("reviewer must be a mapping")
    reviewer_id = _text(reviewer.get("identity"), "reviewer.identity")
    _text(reviewer.get("expertise"), "reviewer.expertise")
    _text(reviewer.get("affiliation"), "reviewer.affiliation")
    if claim_id != expected_claim_id:
        blockers.append("CLAIM_ID_MISMATCH")
    if statement != expected_statement_sha256:
        blockers.append("STATEMENT_MISMATCH")
    if commit != expected_source_commit:
        blockers.append("SOURCE_COMMIT_MISMATCH")
    if reviewer_id.casefold() == author.casefold():
        blockers.append("REVIEWER_IS_AUTHOR")

    independence = item.get("independence")
    if not isinstance(independence, Mapping):
        raise TypeError("independence must be a mapping")
    if independence.get("not_author") is not True:
        blockers.append("AUTHOR_INDEPENDENCE_NOT_DECLARED")
    if independence.get("not_implementer") is not True:
        blockers.append("IMPLEMENTER_INDEPENDENCE_NOT_DECLARED")
    coi = independence.get("conflict_of_interest")
    if coi not in {"none", "disclosed"}:
        blockers.append("CONFLICT_OF_INTEREST_NOT_ASSESSED")
    if coi == "disclosed":
        _text(independence.get("conflict_disclosure"), "conflict_disclosure")

    method = _text(item.get("review_method"), "review_method")
    scope = _text(item.get("review_scope"), "review_scope")
    _text(item.get("review_date"), "review_date")
    checklist = item.get("checklist")
    if not isinstance(checklist, list) or not checklist:
        raise ValueError("checklist must be a non-empty list")
    seen = set()
    for entry in checklist:
        if not isinstance(entry, Mapping):
            raise TypeError("checklist entries must be mappings")
        cid = _text(entry.get("id"), "checklist.id")
        if cid in seen:
            blockers.append("DUPLICATE_CHECKLIST_ITEM")
        seen.add(cid)
        status = entry.get("status")
        if status == "FAILED":
            blockers.append(f"REVIEW_CHECK_FAILED:{cid}")
        elif status == "NOT_APPLICABLE":
            _text(entry.get("rationale"), f"{cid}.rationale")
        elif status != "PASSED":
            blockers.append(f"INVALID_CHECK_STATUS:{cid}")
        _text(entry.get("finding"), f"{cid}.finding")

    assumptions = item.get("assumptions_reviewed")
    if not isinstance(assumptions, list) or not assumptions or any(
        not isinstance(x, str) or not x.strip() for x in assumptions
    ):
        blockers.append("ASSUMPTIONS_NOT_EXPLICITLY_REVIEWED")

    independent = item.get("independent_check")
    if not isinstance(independent, Mapping):
        raise TypeError("independent_check must be a mapping")
    if independent.get("status") != "PASSED":
        blockers.append("INDEPENDENT_CHECK_NOT_PASSED")
    if independent.get("separate_codebase") is not True:
        blockers.append("INDEPENDENT_CODEBASE_NOT_ESTABLISHED")
    if independent.get("separate_runtime") is not True:
        blockers.append("INDEPENDENT_RUNTIME_NOT_ESTABLISHED")
    _text(independent.get("method"), "independent_check.method")
    _digest(independent.get("artifact_sha256"), "independent_check.artifact_sha256")

    search = item.get("counterexample_analysis")
    if not isinstance(search, Mapping):
        raise TypeError("counterexample_analysis must be a mapping")
    _text(search.get("method"), "counterexample_analysis.method")
    _text(search.get("scope"), "counterexample_analysis.scope")
    if search.get("status") == "COUNTEREXAMPLE_FOUND":
        blockers.append("COUNTEREXAMPLE_FOUND")
    elif search.get("status") != "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE":
        blockers.append("COUNTEREXAMPLE_ANALYSIS_INCOMPLETE")
    if search.get("artifact_sha256") is not None:
        _digest(search["artifact_sha256"], "counterexample_analysis.artifact_sha256")

    objections = item.get("objections")
    if not isinstance(objections, list) or any(not isinstance(x, str) or not x.strip() for x in objections):
        raise ValueError("objections must be a list of non-empty strings")
    evidence = item.get("evidence")
    if not isinstance(evidence, list) or not evidence or any(not isinstance(x, str) or not x.strip() for x in evidence):
        blockers.append("REVIEW_EVIDENCE_REFERENCES_MISSING")
    decision = item.get("decision")
    if decision not in _DECISIONS:
        raise ValueError("invalid review decision")
    if decision == "ACCEPTED" and objections:
        blockers.append("ACCEPTANCE_HAS_UNRESOLVED_OBJECTIONS")
    if decision != "ACCEPTED" and not objections:
        blockers.append("NON_ACCEPTANCE_REQUIRES_OBJECTIONS")
    rationale = _text(item.get("rationale"), "rationale")

    if blockers:
        status = "BLOCKED"
    elif decision == "ACCEPTED":
        status = "REVIEW_ACCEPTED_WITHIN_DECLARED_SCOPE"
    elif decision == "REJECTED":
        status = "REVIEW_REJECTED"
    else:
        status = "FURTHER_TESTING_REQUIRED"
    result = {
        "schema": "imia.independent-review-assessment.v1",
        "claim_id": claim_id, "statement_sha256": statement,
        "source_commit": commit, "reviewer_identity_asserted": reviewer_id,
        "review_method": method, "review_scope": scope, "decision": decision,
        "status": status, "blockers": sorted(set(blockers)),
        "objections": list(objections), "rationale": rationale,
        "limits": {
            "reviewer_identity_authenticated": False,
            "independence_externally_audited": False,
            "evidence_artifacts_inspected": False,
            "mathematical_truth_established": False,
            "formal_proof_kernel_checked": False,
            "acceptance_scope_limited_to_declared_domain": True,
        },
    }
    result["record_fingerprint"] = _hash(result)
    return result


def verify_independent_review_fingerprint(record: Mapping[str, Any]) -> bool:
    if not isinstance(record, Mapping):
        return False
    item = dict(record)
    supplied = item.pop("record_fingerprint", None)
    return isinstance(supplied, str) and bool(_HEX.fullmatch(supplied)) and supplied == _hash(item)
