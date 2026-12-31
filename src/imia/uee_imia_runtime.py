"""Fail-closed runtime bridge for canonical UEE events and IMIA authorities."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .research_event_store import ResearchEventStore, event_digest

CATALOG_SCHEMA = "imia.eventuality_catalog.v1"
REGISTRY_ID = "imia.omega.universal_eventuality_registry"
RUNTIME_EVENT_RECORDED = "UEE_IMIA_RUNTIME_EVENT_RECORDED"
ZERO_DIGEST = "0" * 64


class RuntimeBridgeError(ValueError):
    """A required runtime assurance boundary could not be verified."""


def _snapshot(raw: bytes, expected: str, label: str) -> dict[str, Any]:
    if not isinstance(raw, bytes):
        raise TypeError(f"{label} snapshot must be bytes")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise RuntimeBridgeError(f"{label} expected SHA-256 must be lowercase hexadecimal")
    if hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeBridgeError(f"{label} snapshot digest mismatch")
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeBridgeError(f"{label} snapshot is not valid UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise RuntimeBridgeError(f"{label} snapshot root must be an object")
    return value


def validate_uee_snapshots(catalog_bytes: bytes, registry_bytes: bytes, *,
                           catalog_sha256: str, registry_sha256: str):
    """Validate byte-pinned canonical snapshots and return event definitions."""
    catalog = _snapshot(catalog_bytes, catalog_sha256, "catalog")
    registry = _snapshot(registry_bytes, registry_sha256, "registry")
    if catalog.get("schema") != CATALOG_SCHEMA:
        raise RuntimeBridgeError("unsupported canonical catalog schema")
    if registry.get("registry_id") != REGISTRY_ID or registry.get("catalog_schema") != CATALOG_SCHEMA:
        raise RuntimeBridgeError("unsupported canonical registry identity/schema")
    if registry.get("catalog_event_count") != catalog.get("event_count"):
        raise RuntimeBridgeError("registry/catalog event-count mismatch")
    expected_authorities = {
        "event_store": "ResearchEventStore",
        "evidence_registry": "CampaignEvidenceRegistry",
        "governance": "TECT-X",
        "competing_registries_prohibited": True,
    }
    if registry.get("authoritative_integrations") != expected_authorities:
        raise RuntimeBridgeError("registry authority declaration is missing or changed")
    source = catalog.get("events")
    target = registry.get("events")
    if not isinstance(source, list) or not isinstance(target, list):
        raise RuntimeBridgeError("catalog and registry events must be arrays")
    count = catalog.get("event_count")
    if not isinstance(count, int) or isinstance(count, bool) or count != 160:
        raise RuntimeBridgeError("expected canonical 160-event inventory")
    if len(source) != count or len(target) != count:
        raise RuntimeBridgeError("catalog/registry event inventory is incomplete")
    expected_ids = [f"E{i:03d}" for i in range(1, count + 1)]
    try:
        source_ids = [item["event_id"] for item in source]
        target_ids = [item["event_id"] for item in target]
    except (KeyError, TypeError) as exc:
        raise RuntimeBridgeError("event entry is missing event_id") from exc
    if source_ids != expected_ids or target_ids != expected_ids:
        raise RuntimeBridgeError("event IDs must be unique, contiguous, and ordered E001..E160")
    by_id = dict(zip(target_ids, target, strict=True))
    fields = ("domain", "trigger", "precondition", "eventuality", "required_response",
              "proposed_transition", "evidence_required", "failure_response",
              "recovery_action", "terminal_disposition")
    for item in source:
        other = by_id[item["event_id"]]
        if any(item.get(field) != other.get(field) for field in fields):
            raise RuntimeBridgeError(f"catalog/registry definition drift for {item['event_id']}")
    return catalog, registry, by_id


def record_uee_runtime_event(
    store: ResearchEventStore, session_id: str, *, event_id: str,
    catalog_bytes: bytes, registry_bytes: bytes, catalog_sha256: str,
    registry_sha256: str, evidence_registry: Any, campaign_run_id: str,
    tect_controller: Any, actor: str, rationale: str,
) -> dict[str, Any]:
    """Validate existing authorities and append an observation; mutate none of them."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    for name, value in (("session_id", session_id), ("actor", actor), ("rationale", rationale)):
        if not isinstance(value, str) or not value.strip():
            raise RuntimeBridgeError(f"{name} is required")
    if not isinstance(event_id, str) or not re.fullmatch(r"E\d{3}", event_id):
        raise RuntimeBridgeError("event_id must use canonical E### form")
    catalog, registry, definitions = validate_uee_snapshots(
        catalog_bytes, registry_bytes, catalog_sha256=catalog_sha256,
        registry_sha256=registry_sha256)
    definition = definitions.get(event_id)
    if definition is None:
        raise RuntimeBridgeError(f"unknown canonical event: {event_id}")

    if not callable(getattr(evidence_registry, "validate_campaign", None)):
        raise RuntimeBridgeError("CampaignEvidenceRegistry-compatible authority is required")
    campaign = getattr(evidence_registry, "campaigns", {}).get(campaign_run_id)
    if campaign is None:
        raise RuntimeBridgeError("campaign run is not registered")
    validation = evidence_registry.validate_campaign(campaign)
    if not validation.valid:
        raise RuntimeBridgeError("campaign validation failed: " + "; ".join(validation.errors))
    evidence_ids = tuple(campaign.evidence_ids)
    if not evidence_ids or not validation.resolved_evidence:
        raise RuntimeBridgeError("campaign must resolve at least one evidence record")
    if not (validation.output_digest_verified and validation.reproduction_digest_verified
            and validation.reproduction_output_matches):
        raise RuntimeBridgeError("campaign execution/reproduction integrity checks are incomplete")

    if not callable(getattr(tect_controller, "history", None)):
        raise RuntimeBridgeError("explicit TECT-X controller history is required")
    decisions = [item for item in tect_controller.history()
                 if getattr(item, "claim_id", None) == campaign.claim_id]
    if not decisions:
        raise RuntimeBridgeError("no TECT-X decision exists for campaign claim")
    decision = decisions[-1]
    action = getattr(decision, "action", "")
    if action not in {"supported", "reproduced"}:
        raise RuntimeBridgeError("TECT-X claim is not in an accepting state")
    if not set(evidence_ids).issubset(set(getattr(decision, "evidence", ()))):
        raise RuntimeBridgeError("TECT-X decision does not reference all campaign evidence")
    if action == "reproduced" and not str(getattr(decision, "reproduction", "")).strip():
        raise RuntimeBridgeError("TECT-X reproduction decision lacks reproduction reference")

    history = store.read_events(session_id)
    payload = {
        "event_id": event_id,
        "event_definition": definition,
        "catalog": {"schema": catalog["schema"], "sha256": catalog_sha256,
                    "event_count": catalog["event_count"]},
        "registry": {"registry_id": registry["registry_id"],
                     "registry_version": registry.get("registry_version"),
                     "sha256": registry_sha256},
        "campaign": {
            "run_id": campaign.run_id, "claim_id": campaign.claim_id,
            "evidence_ids": list(evidence_ids),
            "output_digest_verified": validation.output_digest_verified,
            "reproduction_digest_verified": validation.reproduction_digest_verified,
            "reproduction_output_matches": validation.reproduction_output_matches,
        },
        "tect_x_observation": {
            "claim_id": campaign.claim_id, "decision": action,
            "actor": getattr(decision, "actor", None),
            "rationale": getattr(decision, "rationale", None),
            "evidence": list(getattr(decision, "evidence", ())),
            "reproduction": getattr(decision, "reproduction", ""),
        },
        "actor": actor, "rationale": rationale,
        "assurance_boundary": {
            "event_store": "durable append-only hash-chained record",
            "campaign_evidence_registry": "validated in-memory authority; persistence not established",
            "tect_x": "observed explicit in-memory decision; persistence/authentication not established",
            "coverage_promoted": False, "claim_transition_performed": False,
            "scientific_truth_established": False, "source_authenticity_established": False,
        },
    }
    event = {
        "sequence": len(history), "event_type": RUNTIME_EVENT_RECORDED,
        "payload": payload,
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
        "event_digest": "",
    }
    event["event_digest"] = event_digest(event)
    store.append_event(session_id, event)
    return event
