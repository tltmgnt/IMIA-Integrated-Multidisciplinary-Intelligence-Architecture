"""Explicit bridge from researcher workspace references to IMIA registries.

Linking records provenance and a reference in the ProofRegistry. It does not
assess evidence, authenticate sources, or change a claim's review status.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .evidence import EvidenceRecord
from .proof_registry import Claim, ProofRegistry
from .research_workspace import load_workspace, _save


EVIDENCE_STORE_SCHEMA = "imia.workspace-evidence.v1"
LINK_METHOD = "research_workspace_reference_v1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: str | Path, data: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _load_evidence_store(path: str | Path) -> dict:
    target = Path(path)
    if not target.exists():
        return {"schema_version": EVIDENCE_STORE_SCHEMA, "records": []}
    data = json.loads(target.read_text(encoding="utf-8"))
    if (not isinstance(data, dict)
            or data.get("schema_version") != EVIDENCE_STORE_SCHEMA
            or not isinstance(data.get("records"), list)):
        raise ValueError("unsupported or malformed workspace evidence registry")
    return data


def link_workspace_evidence(
    workspace_path: str | Path,
    project_id: str,
    evidence_id: str,
    *,
    claim_registry_path: str | Path,
    evidence_registry_path: str | Path,
    claim_id: str,
) -> dict:
    """Register one workspace reference and link it to an existing claim.

    Each JSON file is atomically replaced individually. The operation is
    idempotent and safe to retry after an interrupted multi-file write, but the
    three-file update is not a single filesystem transaction.
    """
    workspace = load_workspace(workspace_path)
    project = next((item for item in workspace["projects"] if item["id"] == project_id), None)
    if project is None:
        raise KeyError(f"unknown project {project_id!r}")
    reference = next((item for item in project["evidence"] if item["id"] == evidence_id), None)
    if reference is None:
        raise KeyError(f"unknown workspace evidence {evidence_id!r}")

    registry_path = Path(claim_registry_path)
    if not registry_path.exists():
        raise FileNotFoundError(f"claim registry not found: {registry_path}")
    registry = ProofRegistry.from_dict(json.loads(registry_path.read_text(encoding="utf-8")))
    errors = registry.validate()
    if errors:
        raise ValueError("claim registry is invalid: " + "; ".join(errors))
    claims = {item.id: item for item in registry.claims}
    claim = claims.get(claim_id)
    if claim is None:
        raise KeyError(f"unknown claim {claim_id!r}")

    record = EvidenceRecord(
        evidence_id=evidence_id,
        source_id=f"research-workspace-project:{project_id}",
        locator=reference["uri"],
        evidence_type=reference["kind"],
        collected_at=reference["added_at"],
        method=LINK_METHOD,
        description=reference["label"] + (f": {reference['note']}" if reference.get("note") else ""),
        metadata={
            "workspace_project_id": project_id,
            "workspace_evidence_id": evidence_id,
            "claim_id": claim_id,
            "reference_only": True,
        },
    )
    validation_errors = record.validate()
    if validation_errors:
        raise ValueError("workspace evidence cannot be registered: " + "; ".join(validation_errors))
    digest = record.digest()

    existing_link = reference.get("registry_link")
    if existing_link is not None:
        if existing_link.get("claim_id") != claim_id:
            raise ValueError("workspace evidence is already linked to a different claim")
        if existing_link.get("evidence_digest") != digest:
            raise ValueError("workspace evidence changed after registry linking")
        if evidence_id not in claim.evidence_ids:
            raise ValueError("workspace link exists but claim registry reference is missing")
        return {
            "linked": True,
            "idempotent": True,
            "claim_id": claim_id,
            "claim_status": claim.status,
            "evidence_id": evidence_id,
            "evidence_digest": digest,
            "evidence_assessment": "UNASSESSED",
            "claim_status_changed": False,
        }

    evidence_path = Path(evidence_registry_path)
    evidence_store = _load_evidence_store(evidence_path)
    stored_records = {}
    for raw in evidence_store["records"]:
        stored = EvidenceRecord(**raw)
        if stored.evidence_id in stored_records:
            raise ValueError(f"duplicate evidence id in evidence registry: {stored.evidence_id}")
        if stored.validate():
            raise ValueError(f"invalid evidence record in registry: {stored.evidence_id}")
        stored_records[stored.evidence_id] = stored
    previous = stored_records.get(evidence_id)
    if previous is not None and asdict(previous) != asdict(record):
        raise ValueError("evidence id already exists with different provenance")
    if evidence_id in claim.evidence_ids and previous is None:
        raise ValueError("claim references evidence id absent from evidence registry")

    if previous is None:
        stored_records[evidence_id] = record
        evidence_store["records"] = [
            asdict(stored_records[key]) for key in sorted(stored_records)
        ]
        _atomic_json(evidence_path, evidence_store)

    updated_claim = Claim(
        id=claim.id,
        statement=claim.statement,
        status=claim.status,
        evidence_ids=tuple(sorted(set(claim.evidence_ids) | {evidence_id})),
        provenance=tuple(sorted(set(claim.provenance) | {f"workspace-evidence:{project_id}:{evidence_id}"})),
    )
    registry.claims = [updated_claim if item.id == claim_id else item for item in registry.claims]
    registry_errors = registry.validate()
    if registry_errors:
        raise ValueError("linked claim registry is invalid: " + "; ".join(registry_errors))
    _atomic_json(registry_path, registry.to_dict())

    reference["registry_link"] = {
        "claim_id": claim_id,
        "evidence_digest": digest,
        "linked_at": _now(),
        "claim_status_at_link": claim.status,
        "assessment_status": "UNASSESSED",
    }
    reference["verification_status"] = "unassessed"
    _save(workspace_path, workspace)

    return {
        "linked": True,
        "idempotent": False,
        "claim_id": claim_id,
        "claim_status": claim.status,
        "evidence_id": evidence_id,
        "evidence_digest": digest,
        "evidence_assessment": "UNASSESSED",
        "claim_status_changed": False,
    }
