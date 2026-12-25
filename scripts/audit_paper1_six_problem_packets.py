"""Cross-check six Millennium candidate, reproduction-request, and workspace packets."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

CAMPAIGNS = {
    "riemann-hypothesis": "P1-RH", "p-vs-np": "P1-PNP",
    "navier-stokes": "P1-NS", "yang-mills-mass-gap": "P1-YM",
    "birch-swinnerton-dyer": "P1-BSD", "hodge-conjecture": "P1-HODGE",
}

def _load(root: Path, relative: str, errors: list[str]) -> dict[str, Any] | None:
    try:
        value = json.loads((root / relative).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{relative}: cannot read valid JSON ({exc})")
        return None
    if not isinstance(value, dict):
        errors.append(f"{relative}: top-level JSON value must be an object")
        return None
    return value

def audit_six_problem_packets(root: str | Path = ".") -> dict[str, Any]:
    """Check campaign identity, cross-links, and non-promotion safeguards."""
    base, errors, campaigns = Path(root).resolve(), [], []
    for problem_id, campaign_id in CAMPAIGNS.items():
        candidate_path = f"research/paper1/candidates/{problem_id}.json"
        request_path = f"research/paper1/reproduction-requests/{problem_id}.json"
        workspace_path = f"research/workspaces/millennium/{problem_id}.json"
        candidate = _load(base, candidate_path, errors)
        request = _load(base, request_path, errors)
        workspace = _load(base, workspace_path, errors)
        if candidate is None or request is None or workspace is None:
            continue
        prefix = problem_id
        for label, record in (("candidate", candidate), ("request", request)):
            if record.get("problem_id") != problem_id:
                errors.append(f"{prefix}: {label} problem_id mismatch")
            if record.get("campaign_id") != campaign_id:
                errors.append(f"{prefix}: {label} campaign_id mismatch")
        if candidate.get("schema") != "imia.paper1.unrestricted-candidate-argument.v1":
            errors.append(f"{prefix}: unsupported candidate schema")
        if candidate.get("status") != "RESEARCH_HYPOTHESIS_NOT_PROOF":
            errors.append(f"{prefix}: candidate must remain RESEARCH_HYPOTHESIS_NOT_PROOF")
        if candidate.get("research_mode") != "UNRESTRICTED_MATHEMATICAL_ARGUMENT":
            errors.append(f"{prefix}: unrestricted research mode missing")
        if candidate.get("bounded_computation_policy") != "NOT_USED_AS_ACCEPTANCE_EVIDENCE":
            errors.append(f"{prefix}: bounded computation cannot be acceptance evidence")
        if candidate.get("acceptance_state", {}).get("claim_promotion") != "PROHIBITED":
            errors.append(f"{prefix}: candidate claim promotion must remain prohibited")
        for field in ("known_gap", "proposed_argument_route", "disqualifying_shortcuts_or_falsifiers"):
            if not isinstance(candidate.get(field), str) or not candidate[field].strip():
                errors.append(f"{prefix}: candidate {field} must be explicit")
        request_candidate = request.get("candidate_argument", {})
        if request.get("schema") != "imia.paper1.independent-reproduction-request.v1":
            errors.append(f"{prefix}: unsupported reproduction-request schema")
        if request.get("status") != "AWAITING_INDEPENDENT_REVIEWER":
            errors.append(f"{prefix}: reproduction request must await an independent reviewer")
        if request_candidate.get("path") != candidate_path:
            errors.append(f"{prefix}: reproduction request points to the wrong candidate")
        if request_candidate.get("submission_status") == "NO_ARGUMENT_SUBMITTED" and request_candidate.get("source_argument_sha256") is not None:
            errors.append(f"{prefix}: unsubmitted argument must not have a source digest")
        reviewer = request.get("reviewer", {})
        for field in ("name", "affiliation", "contact", "conflict_declaration"):
            if reviewer.get(field) is not None:
                errors.append(f"{prefix}: reviewer {field} must remain unset until a real reviewer is engaged")
        if reviewer.get("independence_verification") != "PENDING_EXTERNAL_CONFIRMATION":
            errors.append(f"{prefix}: reviewer independence requires external confirmation")
        if request.get("review_decision") != "PENDING":
            errors.append(f"{prefix}: reproduction request must remain pending")
        if "Do not convert this request into an independent reproduction receipt" not in request.get("receipt_policy", ""):
            errors.append(f"{prefix}: anti-fabrication receipt policy missing")
        questions, projects = workspace.get("questions", []), workspace.get("projects", [])
        if workspace.get("schema_version") != "1.0.0":
            errors.append(f"{prefix}: unsupported workspace schema_version")
        if len(questions) != 1 or questions[0].get("id") != f"q-{problem_id}":
            errors.append(f"{prefix}: workspace must contain its single canonical research question")
        if len(projects) != 1 or projects[0].get("id") != f"project-{problem_id}":
            errors.append(f"{prefix}: workspace must contain its single canonical project")
        elif questions and projects[0].get("question_id") != questions[0].get("id"):
            errors.append(f"{prefix}: project/question linkage mismatch")
        workspace_status = workspace.get("interpretation", {}).get("workspace_status", "").lower()
        if "not a proof" not in workspace_status and "no proof" not in workspace_status:
            errors.append(f"{prefix}: workspace must explicitly disclaim proof status")
        campaigns.append({
            "problem_id": problem_id, "campaign_id": campaign_id,
            "candidate_status": candidate.get("status"),
            "reproduction_status": request.get("status"),
            "reviewer_assigned": reviewer.get("name") is not None,
            "argument_submitted": request_candidate.get("submission_status") != "NO_ARGUMENT_SUBMITTED",
            "workspace_question_count": len(questions), "workspace_project_count": len(projects),
        })
    valid = len(campaigns) == len(CAMPAIGNS) and not errors
    return {
        "schema": "imia.paper1.six-problem-packet-audit.v1", "valid": valid,
        "campaigns_expected": len(CAMPAIGNS), "campaigns_audited": len(campaigns),
        "campaigns": campaigns, "errors": errors, "claim_promotion": False,
        "mathematical_proof_verified": False,
        "reviewer_identity_or_independence_verified": False,
        "limitations": [
            "Checks repository packet structure and cross-links only.",
            "Does not validate mathematics, official statement fidelity, reviewer identity, conflicts, or organizational independence.",
            "A valid audit is not proof, independent reproduction, or a Millennium solution.",
        ],
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--output")
    args = parser.parse_args()
    report = audit_six_problem_packets(args.root)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if report["valid"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
