"""Read-only reconciliation of TIC findings, claims, issues and evidence."""
from __future__ import annotations
from typing import Any
from imia.campaign_evidence_registry import CampaignEvidenceRegistry, canonical_digest
from imia.proof_registry import ProofRegistry
from imia.tic_claim_links import TICClaimLinkRegistry
from imia.tic_finding import TICFinding
from imia.tic_finding_evidence import validate_tic_finding_evidence
from imia.tic_research_issues import TICResearchIssueRegistry

SCHEMA = "imia.tic-reconciliation.v1"

def reconcile_tic_state(findings: dict[str, TICFinding], claim_links: TICClaimLinkRegistry,
                        issues: TICResearchIssueRegistry, evidence_registry: CampaignEvidenceRegistry,
                        proof_registry: ProofRegistry,
                        previous_snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build a deterministic, non-mutating cross-registry consistency snapshot."""
    if not isinstance(findings, dict) or any(not isinstance(k, str) or not isinstance(v, TICFinding) for k, v in findings.items()):
        raise TypeError("findings must map finding IDs to TICFinding records")
    if not isinstance(claim_links, TICClaimLinkRegistry) or not isinstance(issues, TICResearchIssueRegistry):
        raise TypeError("invalid TIC link or issue registry")
    if not isinstance(evidence_registry, CampaignEvidenceRegistry) or not isinstance(proof_registry, ProofRegistry):
        raise TypeError("invalid evidence or proof registry")
    errors: list[str] = []
    errors.extend("proof registry: " + x for x in proof_registry.validate())
    for key, finding in sorted(findings.items()):
        if key != finding.finding_id:
            errors.append(f"finding key mismatch: {key}")
        errors.extend(f"finding {key}: " + x for x in finding.validate())
        report = validate_tic_finding_evidence(finding, evidence_registry)
        errors.extend(f"finding {key}: " + x for x in report["errors"])
    errors.extend("claim links: " + x for x in claim_links.validate(findings, proof_registry))
    errors.extend("research issues: " + x for x in issues.validate(
        set(findings), {x.id for x in proof_registry.claims}, set(evidence_registry.evidence)))
    evidence_digests = {k: v.digest() for k, v in sorted(evidence_registry.evidence.items())}
    finding_digests = {k: v.digest() for k, v in sorted(findings.items())}
    claim_digests = {x.id: canonical_digest({"id": x.id, "statement": x.statement,
        "status": x.status, "evidence_ids": list(x.evidence_ids), "provenance": list(x.provenance)})
        for x in sorted(proof_registry.claims, key=lambda item: item.id)}
    dependency_digests = ({f"evidence:{k}": v for k, v in evidence_digests.items()} |
        {f"finding:{k}": v for k, v in finding_digests.items()} |
        {f"claim:{k}": v for k, v in claim_digests.items()})
    previous = previous_snapshot or {}
    if previous_snapshot is not None and (not isinstance(previous_snapshot, dict)
        or previous_snapshot.get("schema") != SCHEMA
        or not isinstance(previous_snapshot.get("dependency_digests"), dict)):
        errors.append("previous snapshot has unsupported schema or missing dependency_digests")
        old: dict[str, str] = {}
    else:
        old = previous.get("dependency_digests", {}) if previous_snapshot else {}
    changed = sorted(k for k in set(old) | set(dependency_digests)
                     if old.get(k) != dependency_digests.get(k)) if previous_snapshot is not None else []
    changed_evidence = {x.split(":", 1)[1] for x in changed if x.startswith("evidence:")}
    changed_findings = {x.split(":", 1)[1] for x in changed if x.startswith("finding:")}
    changed_claims = {x.split(":", 1)[1] for x in changed if x.startswith("claim:")}
    linked_claims: set[str] = set()
    relation_map: dict[str, set[str]] = {}
    for link in claim_links.links:
        if link.finding_id in changed_findings or changed_evidence.intersection(link.evidence_ids):
            linked_claims.add(link.claim_id)
        relation_map.setdefault(link.claim_id, set()).add(link.relation)
    conflicts = sorted(k for k, v in relation_map.items() if {"SUPPORTS", "CONTRADICTS"} <= v)
    affected = linked_claims | changed_claims
    for claim_id in list(affected):
        try:
            affected.update(proof_registry.downstream_impact(claim_id))
        except (KeyError, ValueError):
            errors.append(f"could not compute downstream impact for claim: {claim_id}")
    return {"schema": SCHEMA, "valid": not errors, "errors": sorted(set(errors)),
        "finding_count": len(findings), "claim_count": len(proof_registry.claims),
        "evidence_count": len(evidence_registry.evidence), "issue_count": len(issues.issues),
        "conflicting_claim_ids": conflicts, "changed_dependencies": changed,
        "revalidation_required_claim_ids": sorted(affected), "dependency_digests": dependency_digests,
        "claim_states_mutated": False, "finding_states_mutated": False,
        "scientific_truth_established": False}
