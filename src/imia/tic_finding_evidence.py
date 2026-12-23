"""Resolve TIC finding references against the repository evidence registry.

Checks registry linkage and declared dataset content identity. It does not
authenticate sources, validate measurements, or establish scientific truth.
"""
from __future__ import annotations

from typing import Any

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.tic_finding import TICFinding, TIC_FINDING_SCHEMA


def validate_tic_finding_evidence(
    finding: TICFinding, registry: CampaignEvidenceRegistry
) -> dict[str, Any]:
    """Return a fail-closed linkage report without mutating either input.

    dataset_ref, observation_refs, evidence_refs and optional calibration refs
    must resolve as evidence IDs. Dataset metadata must declare its content digest.
    """
    if not isinstance(finding, TICFinding):
        raise TypeError("finding must be a TICFinding")
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be a CampaignEvidenceRegistry")
    errors = list(finding.validate())
    provenance = finding.provenance if isinstance(finding.provenance, dict) else {}
    calibration_refs = provenance.get("calibration_evidence_refs", [])
    if not isinstance(calibration_refs, list) or any(
        not isinstance(ref, str) or not ref.strip() for ref in calibration_refs
    ):
        errors.append("provenance.calibration_evidence_refs must be a list of non-empty evidence IDs")
        calibration_refs = []
    evidence_refs = [ref for ref in finding.evidence_refs if isinstance(ref, str) and ref.strip()] if isinstance(finding.evidence_refs, tuple) else []
    observation_refs = [ref for ref in finding.observation_refs if isinstance(ref, str) and ref.strip()] if isinstance(finding.observation_refs, tuple) else []
    dataset_ref = finding.dataset_ref if isinstance(finding.dataset_ref, str) and finding.dataset_ref.strip() else ""
    required_refs = set(evidence_refs) | ({dataset_ref} if dataset_ref else set()) | set(observation_refs) | set(calibration_refs)
    missing_links = sorted(required_refs - set(evidence_refs))
    if missing_links:
        errors.append("dataset, observation and calibration references must also appear in evidence_refs: " + ", ".join(missing_links))
    resolved: dict[str, str] = {}
    for evidence_id in sorted(required_refs):
        record = registry.evidence.get(evidence_id)
        if record is None:
            errors.append(f"unresolved evidence reference: {evidence_id}")
            continue
        record_errors = record.validate()
        if record_errors:
            errors.extend(f"evidence {evidence_id}: {issue}" for issue in record_errors)
            continue
        resolved[evidence_id] = record.digest()
    dataset_record = registry.evidence.get(dataset_ref) if dataset_ref else None
    dataset_digest_verified = False
    if dataset_record is not None:
        metadata = dataset_record.metadata if isinstance(dataset_record.metadata, dict) else {}
        metadata_digest = metadata.get("sha256", metadata.get("content_sha256"))
        if metadata_digest is None:
            errors.append("dataset evidence metadata must declare sha256 or content_sha256")
        elif metadata_digest != finding.dataset_sha256:
            errors.append("dataset digest does not match registered evidence metadata")
        else:
            dataset_digest_verified = True
    return {
        "schema": f"{TIC_FINDING_SCHEMA}.evidence-validation.v1",
        "finding_id": finding.finding_id,
        "valid": not errors,
        "errors": sorted(set(errors)),
        "resolved_evidence": resolved,
        "unresolved_evidence_refs": sorted(required_refs - set(resolved)),
        "dataset_digest_verified": dataset_digest_verified,
        "sources_authenticated": False,
        "measurements_validated": False,
        "scientific_truth_established": False,
    }