import json

import pytest

from imia.proof_registry import Claim, ProofRegistry
from imia.research_workspace import add_evidence, add_project, init_workspace, load_workspace
from imia.research_workspace_registry import link_workspace_evidence


def _setup(tmp_path, status="REPRODUCED"):
    workspace_path = tmp_path / "workspace.json"
    init_workspace(workspace_path)
    project = add_project(workspace_path, title="Investigation", pathway_id="mathematics")
    evidence = add_evidence(
        workspace_path, project["id"], label="Candidate paper",
        uri="https://example.org/paper", kind="paper", note="Not yet reviewed",
    )
    claim_path = tmp_path / "proof-registry.json"
    registry = ProofRegistry(claims=[Claim("claim-1", "A scoped proposition", status)])
    claim_path.write_text(json.dumps(registry.to_dict()), encoding="utf-8")
    evidence_path = tmp_path / "evidence-registry.json"
    return workspace_path, project, evidence, claim_path, evidence_path


def test_link_registers_typed_provenance_and_preserves_claim_status(tmp_path):
    workspace, project, evidence, claims, evidence_store = _setup(tmp_path)
    result = link_workspace_evidence(
        workspace, project["id"], evidence["id"],
        claim_registry_path=claims, evidence_registry_path=evidence_store,
        claim_id="claim-1",
    )
    registry = ProofRegistry.from_dict(json.loads(claims.read_text()))
    claim = registry.claims[0]
    stored = json.loads(evidence_store.read_text())["records"][0]
    workspace_record = load_workspace(workspace)["projects"][0]["evidence"][0]

    assert result["linked"] is True
    assert result["claim_status_changed"] is False
    assert result["evidence_assessment"] == "UNASSESSED"
    assert claim.status == "REPRODUCED"
    assert evidence["id"] in claim.evidence_ids
    assert f"workspace-evidence:{project['id']}:{evidence['id']}" in claim.provenance
    assert stored["source_id"] == f"research-workspace-project:{project['id']}"
    assert stored["locator"] == "https://example.org/paper"
    assert stored["metadata"]["reference_only"] is True
    assert workspace_record["verification_status"] == "unassessed"
    assert workspace_record["registry_link"]["claim_id"] == "claim-1"


def test_link_is_idempotent_and_does_not_duplicate_records(tmp_path):
    workspace, project, evidence, claims, evidence_store = _setup(tmp_path)
    kwargs = dict(
        claim_registry_path=claims, evidence_registry_path=evidence_store,
        claim_id="claim-1",
    )
    first = link_workspace_evidence(workspace, project["id"], evidence["id"], **kwargs)
    second = link_workspace_evidence(workspace, project["id"], evidence["id"], **kwargs)
    assert first["idempotent"] is False
    assert second["idempotent"] is True
    assert len(json.loads(evidence_store.read_text())["records"]) == 1
    registry = ProofRegistry.from_dict(json.loads(claims.read_text()))
    assert len(registry.claims[0].evidence_ids) == 1


def test_link_rejects_unknown_claim_without_creating_evidence_record(tmp_path):
    workspace, project, evidence, claims, evidence_store = _setup(tmp_path)
    with pytest.raises(KeyError, match="unknown claim"):
        link_workspace_evidence(
            workspace, project["id"], evidence["id"],
            claim_registry_path=claims, evidence_registry_path=evidence_store,
            claim_id="missing",
        )
    assert not evidence_store.exists()
    assert "registry_link" not in load_workspace(workspace)["projects"][0]["evidence"][0]


def test_link_rejects_retargeting_existing_workspace_reference(tmp_path):
    workspace, project, evidence, claims, evidence_store = _setup(tmp_path)
    registry = ProofRegistry(claims=[
        Claim("claim-1", "First claim", "SUPPORTED"),
        Claim("claim-2", "Second claim", "PROPOSED"),
    ])
    claims.write_text(json.dumps(registry.to_dict()), encoding="utf-8")
    link_workspace_evidence(
        workspace, project["id"], evidence["id"],
        claim_registry_path=claims, evidence_registry_path=evidence_store,
        claim_id="claim-1",
    )
    with pytest.raises(ValueError, match="already linked to a different claim"):
        link_workspace_evidence(
            workspace, project["id"], evidence["id"],
            claim_registry_path=claims, evidence_registry_path=evidence_store,
            claim_id="claim-2",
        )


def test_link_rejects_corrupt_or_invalid_claim_registry(tmp_path):
    workspace, project, evidence, claims, evidence_store = _setup(tmp_path)
    claims.write_text(json.dumps({"schema_version": "wrong"}), encoding="utf-8")
    with pytest.raises((KeyError, ValueError, TypeError)):
        link_workspace_evidence(
            workspace, project["id"], evidence["id"],
            claim_registry_path=claims, evidence_registry_path=evidence_store,
            claim_id="claim-1",
        )


def test_link_refuses_changed_evidence_after_registration(tmp_path):
    workspace, project, evidence, claims, evidence_store = _setup(tmp_path)
    link_workspace_evidence(
        workspace, project["id"], evidence["id"],
        claim_registry_path=claims, evidence_registry_path=evidence_store,
        claim_id="claim-1",
    )
    data = load_workspace(workspace)
    data["projects"][0]["evidence"][0]["note"] = "Edited after registry registration"
    workspace.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="changed after registry linking"):
        link_workspace_evidence(
            workspace, project["id"], evidence["id"],
            claim_registry_path=claims, evidence_registry_path=evidence_store,
            claim_id="claim-1",
        )
