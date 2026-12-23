"""Explicit, non-promoting links from TIC findings to claims and hypotheses.

Proposals are immutable records. Reviews are separate append-only events; a review
never rewrites the original proposal or mutates ProofRegistry claim state.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Any

from imia.proof_registry import ProofRegistry
from imia.tic_finding import TICFinding

LINK_RELATIONS = frozenset({"SUPPORTS", "CONTRADICTS", "QUALIFIES", "ADDRESSES"})
REVIEW_STATES = frozenset({"PENDING_REVIEW", "ACCEPTED", "REJECTED", "NEEDS_MORE_EVIDENCE"})
REVIEW_DECISIONS = REVIEW_STATES - {"PENDING_REVIEW"}
SCHEMA = "imia.tic-claim-links.v1"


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


@dataclass(frozen=True)
class TICClaimLinkReview:
    """Immutable review event associated with a proposal."""
    link_id: str
    decision: str
    reviewer: str
    review_record_id: str


@dataclass
class TICClaimLinkRegistry:
    """Append-only proposal and review-event registry; never mutates ProofRegistry."""
    links: list[TICClaimLink] = field(default_factory=list)
    review_events: list[TICClaimLinkReview] = field(default_factory=list)

    def propose(
        self, finding: TICFinding, proof_registry: ProofRegistry, *,
        link_id: str, claim_id: str, relation: str, rationale: str,
        evidence_ids: tuple[str, ...] | None = None,
    ) -> TICClaimLink:
        if not isinstance(finding, TICFinding):
            raise TypeError("finding must be a TICFinding")
        if not isinstance(proof_registry, ProofRegistry):
            raise TypeError("proof_registry must be a ProofRegistry")
        if finding.validate():
            raise ValueError("cannot link structurally invalid TIC finding")
        if proof_registry.validate():
            raise ValueError("proof registry is structurally invalid")
        if not isinstance(link_id, str) or not link_id.strip():
            raise ValueError("link_id is required")
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id is required")
        if any(item.link_id == link_id for item in self.links):
            raise ValueError(f"duplicate TIC claim link: {link_id}")
        if not isinstance(relation, str) or relation not in LINK_RELATIONS:
            raise ValueError("unsupported finding-to-claim relation")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("link rationale is required")
        if not any(item.id == claim_id for item in proof_registry.claims):
            raise ValueError(f"claim or hypothesis is not registered: {claim_id}")
        if evidence_ids is None:
            selected = tuple(finding.evidence_refs)
        else:
            if isinstance(evidence_ids, (str, bytes)):
                raise ValueError("evidence_ids must be a sequence of evidence references")
            try:
                selected = tuple(evidence_ids)
            except TypeError as exc:
                raise ValueError("evidence_ids must be a sequence of evidence references") from exc
        if not selected or any(not isinstance(item, str) or not item.strip() for item in selected):
            raise ValueError("at least one valid evidence ID is required")
        if len(selected) != len(set(selected)) or not set(selected).issubset(finding.evidence_refs):
            raise ValueError("link evidence IDs must be unique references carried by the finding")
        link = TICClaimLink(
            link_id, finding.finding_id, finding.digest(), claim_id,
            relation, rationale, selected,
        )
        self.links.append(link)
        return link

    def review(
        self, link_id: str, *, decision: str, reviewer: str, review_record_id: str
    ) -> TICClaimLink:
        """Append one review event and return the effective view; proposal stays unchanged."""
        if not isinstance(link_id, str) or not link_id.strip():
            raise ValueError("link_id is required")
        if not isinstance(decision, str) or decision not in REVIEW_DECISIONS:
            raise ValueError("review decision must be ACCEPTED, REJECTED or NEEDS_MORE_EVIDENCE")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("reviewer is required")
        if not isinstance(review_record_id, str) or not review_record_id.strip():
            raise ValueError("review_record_id is required")
        link = next((item for item in self.links if item.link_id == link_id), None)
        if link is None:
            raise KeyError(f"unknown TIC claim link: {link_id}")
        if any(event.link_id == link_id for event in self.review_events):
            raise ValueError("link has already been reviewed")
        self.review_events.append(TICClaimLinkReview(
            link_id, decision, reviewer, review_record_id
        ))
        return replace(
            link, review_state=decision, reviewer=reviewer,
            review_record_id=review_record_id,
        )

    def current_link(self, link_id: str) -> TICClaimLink:
        """Return the proposal with its review state overlaid, without rewriting history."""
        link = next((item for item in self.links if item.link_id == link_id), None)
        if link is None:
            raise KeyError(f"unknown TIC claim link: {link_id}")
        event = next((item for item in self.review_events if item.link_id == link_id), None)
        if event is None:
            return link
        return replace(
            link, review_state=event.decision, reviewer=event.reviewer,
            review_record_id=event.review_record_id,
        )

    def validate(self, findings: dict[str, TICFinding], proof_registry: ProofRegistry) -> list[str]:
        errors: list[str] = []
        if not isinstance(findings, dict):
            raise TypeError("findings must be a dictionary keyed by finding_id")
        if not isinstance(proof_registry, ProofRegistry):
            raise TypeError("proof_registry must be a ProofRegistry")
        registry_errors = proof_registry.validate()
        if registry_errors:
            errors.extend(f"invalid proof registry: {item}" for item in registry_errors)

        seen: set[str] = set()
        claim_ids = {item.id for item in proof_registry.claims}
        link_ids: set[str] = set()
        for link in self.links:
            if not isinstance(link, TICClaimLink):
                errors.append("invalid link record type")
                continue
            if not isinstance(link.link_id, str) or not link.link_id.strip():
                errors.append("link id must not be empty")
            if link.link_id in seen:
                errors.append(f"duplicate link id: {link.link_id}")
            seen.add(link.link_id)
            link_ids.add(link.link_id)
            finding = findings.get(link.finding_id)
            if finding is None:
                errors.append(f"unresolved finding: {link.finding_id}")
            elif not isinstance(finding, TICFinding):
                errors.append(f"invalid finding record: {link.finding_id}")
            else:
                if finding.validate():
                    errors.append(f"invalid finding: {link.finding_id}")
                elif finding.digest() != link.finding_digest:
                    errors.append(f"finding digest changed: {link.finding_id}")
                if not set(link.evidence_ids).issubset(finding.evidence_refs):
                    errors.append(f"link evidence not present in finding: {link.link_id}")
            if link.claim_id not in claim_ids:
                errors.append(f"unresolved claim or hypothesis: {link.claim_id}")
            if not isinstance(link.relation, str) or link.relation not in LINK_RELATIONS:
                errors.append(f"invalid relation: {link.link_id}")
            if link.review_state != "PENDING_REVIEW":
                errors.append(f"proposal record must remain PENDING_REVIEW: {link.link_id}")
            if link.reviewer or link.review_record_id:
                errors.append(f"proposal record contains mutable review metadata: {link.link_id}")

        reviewed: set[str] = set()
        for event in self.review_events:
            if not isinstance(event, TICClaimLinkReview):
                errors.append("invalid review event type")
                continue
            if event.link_id not in link_ids:
                errors.append(f"review references unknown link: {event.link_id}")
            if event.link_id in reviewed:
                errors.append(f"duplicate review event: {event.link_id}")
            reviewed.add(event.link_id)
            if not isinstance(event.decision, str) or event.decision not in REVIEW_DECISIONS:
                errors.append(f"invalid review decision: {event.link_id}")
            if not isinstance(event.reviewer, str) or not event.reviewer.strip():
                errors.append(f"reviewer metadata missing: {event.link_id}")
            if not isinstance(event.review_record_id, str) or not event.review_record_id.strip():
                errors.append(f"review record metadata missing: {event.link_id}")
        return sorted(errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "links": [asdict(item) for item in self.links],
            "review_events": [asdict(item) for item in self.review_events],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TICClaimLinkRegistry":
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            raise ValueError("unsupported TIC claim-link schema")
        raw_links = data.get("links", [])
        raw_events = data.get("review_events", [])
        if not isinstance(raw_links, list) or not isinstance(raw_events, list):
            raise ValueError("links and review_events must be lists")
        allowed_link_fields = set(TICClaimLink.__dataclass_fields__)
        links: list[TICClaimLink] = []
        migrated_events: list[TICClaimLinkReview] = []
        for item in raw_links:
            if not isinstance(item, dict) or set(item) - allowed_link_fields:
                raise ValueError("invalid TIC claim-link record")
            values = dict(item)
            values["evidence_ids"] = tuple(values.get("evidence_ids", ()))
            legacy_state = values.get("review_state", "PENDING_REVIEW")
            legacy_reviewer = values.get("reviewer", "")
            legacy_record = values.get("review_record_id", "")
            if legacy_state != "PENDING_REVIEW":
                if legacy_state not in REVIEW_DECISIONS or not legacy_reviewer or not legacy_record:
                    raise ValueError("invalid legacy review metadata")
                migrated_events.append(TICClaimLinkReview(
                    values["link_id"], legacy_state, legacy_reviewer, legacy_record
                ))
                values.update(review_state="PENDING_REVIEW", reviewer="", review_record_id="")
            links.append(TICClaimLink(**values))
        allowed_event_fields = set(TICClaimLinkReview.__dataclass_fields__)
        events = list(migrated_events)
        for item in raw_events:
            if not isinstance(item, dict) or set(item) != allowed_event_fields:
                raise ValueError("invalid TIC claim-link review event")
            events.append(TICClaimLinkReview(**item))
        registry = cls(links=links, review_events=events)
        if len({item.link_id for item in links}) != len(links):
            raise ValueError("duplicate TIC claim link")
        if len({item.link_id for item in events}) != len(events):
            raise ValueError("duplicate TIC claim-link review event")
        return registry
