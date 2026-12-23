"""First-class contradiction, counterexample and evidence-gap records for TIC."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

RECORD_KINDS = frozenset({"CONTRADICTION", "COUNTEREXAMPLE", "MISSING_EVIDENCE", "UNCERTAINTY"})
RECORD_STATES = frozenset({"OPEN", "UNDER_REVIEW", "RESOLVED", "REJECTED", "INCONCLUSIVE"})
UNCERTAINTY_KINDS = frozenset({"UNKNOWN", "UNBOUNDED", "BOUNDED", "CALIBRATED", "CONFLICTING"})


@dataclass(frozen=True)
class TICResearchIssue:
    issue_id: str
    kind: str
    finding_ids: tuple[str, ...]
    claim_ids: tuple[str, ...]
    summary: str
    evidence_ids: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    uncertainty_kind: str = "UNKNOWN"
    resolution_criteria: tuple[str, ...] = ()
    state: str = "OPEN"
    review_record_id: str = ""


@dataclass
class TICResearchIssueRegistry:
    """Explicit issue ledger; records do not mutate claims or finding status."""
    issues: list[TICResearchIssue] = field(default_factory=list)

    def add(self, issue: TICResearchIssue) -> TICResearchIssue:
        errors = validate_issue(issue)
        if errors:
            raise ValueError("; ".join(errors))
        if any(item.issue_id == issue.issue_id for item in self.issues):
            raise ValueError(f"duplicate issue id: {issue.issue_id}")
        self.issues.append(issue)
        return issue

    def validate(self, finding_ids: set[str], claim_ids: set[str], evidence_ids: set[str]) -> list[str]:
        errors: list[str] = []
        seen: set[str] = set()
        for issue in self.issues:
            errors.extend(validate_issue(issue))
            if issue.issue_id in seen:
                errors.append(f"duplicate issue id: {issue.issue_id}")
            seen.add(issue.issue_id)
            for ref in issue.finding_ids:
                if ref not in finding_ids:
                    errors.append(f"unresolved finding reference: {ref}")
            for ref in issue.claim_ids:
                if ref not in claim_ids:
                    errors.append(f"unresolved claim reference: {ref}")
            for ref in issue.evidence_ids:
                if ref not in evidence_ids:
                    errors.append(f"unresolved evidence reference: {ref}")
        return sorted(set(errors))

    def resolution_plan(self, issue_id: str) -> dict[str, Any]:
        issue = next((item for item in self.issues if item.issue_id == issue_id), None)
        if issue is None:
            raise KeyError(f"unknown issue: {issue_id}")
        return {
            "issue_id": issue.issue_id,
            "state": issue.state,
            "required_evidence": list(issue.missing_evidence),
            "resolution_criteria": list(issue.resolution_criteria),
            "claim_mutated": False,
            "finding_promoted": False,
        }

    def to_dict(self) -> dict[str, Any]:
        return {"schema": "imia.tic-research-issues.v1", "issues": [asdict(x) for x in self.issues]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TICResearchIssueRegistry":
        if not isinstance(data, dict) or data.get("schema") != "imia.tic-research-issues.v1":
            raise ValueError("unsupported TIC research-issue schema")
        items = []
        for raw in data.get("issues", []):
            values = dict(raw)
            for key in ("finding_ids", "claim_ids", "evidence_ids", "missing_evidence", "resolution_criteria"):
                values[key] = tuple(values.get(key, ()))
            items.append(TICResearchIssue(**values))
        return cls(items)


def validate_issue(issue: TICResearchIssue) -> list[str]:
    errors: list[str] = []
    if not isinstance(issue, TICResearchIssue):
        return ["issue must be a TICResearchIssue"]
    if not issue.issue_id.strip() or not issue.summary.strip():
        errors.append("issue id and summary are required")
    if issue.kind not in RECORD_KINDS:
        errors.append(f"unsupported issue kind: {issue.kind}")
    if issue.state not in RECORD_STATES:
        errors.append(f"unsupported issue state: {issue.state}")
    if issue.uncertainty_kind not in UNCERTAINTY_KINDS:
        errors.append(f"unsupported uncertainty kind: {issue.uncertainty_kind}")
    for label, refs in (("finding_ids", issue.finding_ids), ("claim_ids", issue.claim_ids),
                        ("evidence_ids", issue.evidence_ids), ("missing_evidence", issue.missing_evidence)):
        if len(refs) != len(set(refs)) or any(not isinstance(x, str) or not x.strip() for x in refs):
            errors.append(f"{label} must contain unique non-empty identifiers")
    if issue.kind in {"CONTRADICTION", "COUNTEREXAMPLE"} and not issue.finding_ids:
        errors.append(f"{issue.kind.lower()} requires at least one finding reference")
    if issue.kind == "MISSING_EVIDENCE" and not issue.missing_evidence:
        errors.append("missing-evidence issue requires missing_evidence entries")
    if issue.state in {"RESOLVED", "REJECTED"} and not issue.review_record_id.strip():
        errors.append("resolved/rejected issue requires a review_record_id")
    return errors