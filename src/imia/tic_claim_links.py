"""Explicit, non-promoting links from TIC findings to claims and hypotheses."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from imia.proof_registry import ProofRegistry
from imia.tic_finding import TICFinding

LINK_RELATIONS = frozenset({"SUPPORTS", "CONTRADICTS", "QUALIFIES", "ADDRESSES"})
REVIEW_STATES = frozenset({"PENDING_REVIEW", "ACCEPTED", "REJECTED", "NEEDS_MORE_EVIDENCE"})


@dataclass(frozen=True)
class TICClaimLink:
    link_id: str
    finding_id: str
    finding_digest: str
    claim_id: str
    relation: str
    rationale: str
    evidence_ids: tuple[str, ...]
    review_state: str = "PENDING_REVIEW"
    reviewer: str = ""
    review_record_id: str = ""


@dataclass
class TICClaimLinkRegistry:
    """Append-only-by-convention link records; never mutates ProofRegistry claims."""
    links: list[TICClaimLink] = field(default_factory=list)

    def propose(
        self, finding: TICFinding, proof_registry: ProofRegistry, *,
        link_id: str, claim_id: str, relation: str, rationale: str,
        evidence_ids: tuple[str, ...] | None = None,
    ) -> TICClaimLink:
        if not isinstance(finding, TICFinding):
            raise TypeError("finding must be a TICFinding")
        if finding.validate():
            raise ValueError("cannot link structurally invalid TIC finding")
        if proof_registry.validate():
            raise ValueError("proof registry is structurally invalid")
        if not isinstance(link_id, str) or not link_id.strip():
            raise ValueError("link_id is required")
        if any(item.link_id == link_id for item in self.links):
            raise ValueError(f"duplicate TIC claim link: {link_id}")
        if relation not in LINK_RELATIONS:
            raise ValueError("unsupported finding-to-claim relation")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("link rationale is required")
        claim = next((item for item in proof_registry.claims if item.id == claim_id), None)
        if claim is None:
            raise ValueError(f"claim or hypothesis is not registered: {claim_id}")
        selected = tuple(finding.evidence_refs if evidence_ids is None else evidence_ids)
        if not selected or any(not isinstance(item, str) or not item.strip() for item in selected):
            raise ValueError("at least one valid evidence ID is required")
        if len(selected) != len(set(selected)) or not set(selected).issubset(finding.evidence_refs):
            raise ValueError("link evidence IDs must be unique references carried by the finding")
        link = TICClaimLink(link_id, finding.finding_id, finding.digest(), claim_id,
                            relation, rationale, selected)
        self.links.append(link)
        return link

    def review(
        self, link_id: str, *, decision: str, reviewer: str, review_record_id: str
    ) -> TICClaimLink:
        """Record link review only; claim status and claim evidence are never changed."""
        if decision not in REVIEW_STATES - {"PENDING_REVIEW"}:
            raise ValueError("review decision must be ACCEPTED, REJECTED or NEEDS_MORE_EVIDENCE")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("reviewer is required")
        if not isinstance(review_record_id, str) or not review_record_id.strip():
            raise ValueError("review_record_id is required")
        for index, link in enumerate(self.links):
            if link.link_id == link_id:
                if link.review_state != "PENDING_REVIEW":
                    raise ValueError("link has already been reviewed")
                reviewed = TICClaimLink(**{**asdict(link), "review_state": decision,
                                           "reviewer": reviewer, "review_record_id": review_record_id})
                self.links[index] = reviewed
                return reviewed
        raise KeyError(f"unknown TIC claim link: {link_id}")

    def validate(self, findings: dict[str, TICFinding], proof_registry: ProofRegistry) -> list[str]:
        errors: list[str] = []
        seen: set[str] = set()
        claims = {item.id for item in proof_registry.claims}
        for link in self.links:
            if link.link_id in seen:
                errors.append(f"duplicate link id: {link.link_id}")
            seen.add(link.link_id)
            finding = findings.get(link.finding_id)
            if finding is None:
                errors.append(f"unresolved finding: {link.finding_id}")
            elif finding.digest() != link.finding_digest:
                errors.append(f"finding digest changed: {link.finding_id}")
            if link.claim_id not in claims:
                errors.append(f"unresolved claim or hypothesis: {link.claim_id}")
            if link.relation not in LINK_RELATIONS:
                errors.append(f"invalid relation: {link.link_id}")
            if link.review_state not in REVIEW_STATES:
                errors.append(f"invalid review state: {link.link_id}")
            if finding is not None and not set(link.evidence_ids).issubset(finding.evidence_refs):
                errors.append(f"link evidence not present in finding: {link.link_id}")
            if link.review_state != "PENDING_REVIEW" and (not link.reviewer.strip() or not link.review_record_id.strip()):
                errors.append(f"review metadata missing: {link.link_id}")
        return sorted(errors)

    def to_dict(self) -> dict[str, Any]:
        return {"schema": "imia.tic-claim-links.v1", "links": [asdict(item) for item in self.links]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TICClaimLinkRegistry":
        if not isinstance(data, dict) or data.get("schema") != "imia.tic-claim-links.v1":
            raise ValueError("unsupported TIC claim-link schema")
        return cls([TICClaimLink(**{**item, "evidence_ids": tuple(item.get("evidence_ids", ()))})
                    for item in data.get("links", [])])