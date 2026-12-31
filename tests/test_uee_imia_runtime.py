import hashlib
import json
from types import SimpleNamespace

import pytest

from imia.research_event_store import ResearchEventStore
from imia.uee_imia_runtime import (
    RUNTIME_EVENT_RECORDED,
    RuntimeBridgeError,
    record_uee_runtime_event,
    validate_uee_snapshots,
)


def snapshots():
    fields = {"domain": "test", "trigger": "observed", "precondition": "known",
              "eventuality": "observed condition", "required_response": "record",
              "proposed_transition": "CONTINUE", "evidence_required": ["raw output"],
              "failure_response": "quarantine", "recovery_action": "retry safely",
              "terminal_disposition": "CONTINUE"}
    catalog_events = [{"event_id": f"E{i:03d}", **fields} for i in range(1, 161)]
    registry_events = [{**item, "mapping_status": "NOT_MAPPED",
                        "dependencies": {"status": "NOT_MAPPED", "upstream_event_ids": [],
                                         "downstream_event_ids": []},
                        "coverage": {key: "NOT_IMPLEMENTED" for key in (
                            "detection", "classification", "handling", "evidence_persistence",
                            "recovery", "governance")}} for item in catalog_events]
    catalog = {"schema": "imia.eventuality_catalog.v1", "event_count": 160,
               "events": catalog_events}
    registry = {
        "registry_id": "imia.omega.universal_eventuality_registry",
        "registry_version": "1.0.0", "catalog_schema": "imia.eventuality_catalog.v1",
        "catalog_event_count": 160,
        "authoritative_integrations": {
            "event_store": "ResearchEventStore", "evidence_registry": "CampaignEvidenceRegistry",
            "governance": "TECT-X", "competing_registries_prohibited": True},
        "events": registry_events}
    c = json.dumps(catalog, separators=(",", ":")).encode()
    r = json.dumps(registry, separators=(",", ":")).encode()
    return c, r, hashlib.sha256(c).hexdigest(), hashlib.sha256(r).hexdigest()


def authorities():
    campaign = SimpleNamespace(run_id="run-1", claim_id="claim-1", evidence_ids=("ev-1",))
    validation = SimpleNamespace(valid=True, errors=(), resolved_evidence=(("ev-1", "a" * 64),),
        output_digest_verified=True, reproduction_digest_verified=True,
        reproduction_output_matches=True)
    registry = SimpleNamespace(campaigns={"run-1": campaign},
                               validate_campaign=lambda _: validation)
    decision = SimpleNamespace(claim_id="claim-1", action="reproduced", actor="reviewer",
        rationale="reproduction accepted", evidence=("ev-1",), reproduction="rep-1")
    controller = SimpleNamespace(history=lambda: (decision,))
    return registry, controller


def test_valid_runtime_event_is_appended_and_authorities_are_not_promoted(tmp_path):
    c, r, cd, rd = snapshots()
    _, _, events = validate_uee_snapshots(c, r, catalog_sha256=cd, registry_sha256=rd)
    assert events["E160"]["event_id"] == "E160"
    evidence, tect = authorities()
    store = ResearchEventStore(tmp_path / "events.sqlite")
    event = record_uee_runtime_event(store, "session", event_id="E001",
        catalog_bytes=c, registry_bytes=r, catalog_sha256=cd, registry_sha256=rd,
        evidence_registry=evidence, campaign_run_id="run-1", tect_controller=tect,
        actor="operator", rationale="record observation")
    assert event["event_type"] == RUNTIME_EVENT_RECORDED
    assert event["payload"]["assurance_boundary"]["coverage_promoted"] is False
    assert store.verify("session")["valid"] is True


def test_digest_tampering_fails_without_append(tmp_path):
    c, r, cd, rd = snapshots()
    evidence, tect = authorities()
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(RuntimeBridgeError, match="digest mismatch"):
        record_uee_runtime_event(store, "session", event_id="E001",
            catalog_bytes=c + b" ", registry_bytes=r, catalog_sha256=cd,
            registry_sha256=rd, evidence_registry=evidence, campaign_run_id="run-1",
            tect_controller=tect, actor="operator", rationale="test")
    assert store.read_events("session") == []


def test_definition_drift_and_nonaccepting_tect_fail_closed(tmp_path):
    c, r, cd, rd = snapshots()
    changed = json.loads(r)
    changed["events"][0]["trigger"] = "changed"
    changed = json.dumps(changed).encode()
    with pytest.raises(RuntimeBridgeError, match="definition drift"):
        validate_uee_snapshots(c, changed, catalog_sha256=cd,
                               registry_sha256=hashlib.sha256(changed).hexdigest())
    evidence, tect = authorities()
    tect.history = lambda: (SimpleNamespace(claim_id="claim-1", action="under_review",
                                            evidence=("ev-1",)),)
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(RuntimeBridgeError, match="not in an accepting state"):
        record_uee_runtime_event(store, "session", event_id="E001",
            catalog_bytes=c, registry_bytes=r, catalog_sha256=cd, registry_sha256=rd,
            evidence_registry=evidence, campaign_run_id="run-1", tect_controller=tect,
            actor="operator", rationale="test")
    assert store.read_events("session") == []


def test_campaign_validation_and_tect_evidence_are_mandatory(tmp_path):
    c, r, cd, rd = snapshots()
    evidence, tect = authorities()
    evidence.validate_campaign = lambda _: SimpleNamespace(valid=False, errors=("missing",))
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(RuntimeBridgeError, match="campaign validation failed"):
        record_uee_runtime_event(store, "session", event_id="E001",
            catalog_bytes=c, registry_bytes=r, catalog_sha256=cd, registry_sha256=rd,
            evidence_registry=evidence, campaign_run_id="run-1", tect_controller=tect,
            actor="operator", rationale="test")
    evidence, tect = authorities()
    tect.history = lambda: (SimpleNamespace(claim_id="claim-1", action="reproduced",
        evidence=(), reproduction="rep-1", actor="reviewer", rationale="no evidence"),)
    with pytest.raises(RuntimeBridgeError, match="does not reference all campaign evidence"):
        record_uee_runtime_event(store, "session", event_id="E001",
            catalog_bytes=c, registry_bytes=r, catalog_sha256=cd, registry_sha256=rd,
            evidence_registry=evidence, campaign_run_id="run-1", tect_controller=tect,
            actor="operator", rationale="test")
    assert store.read_events("session") == []
