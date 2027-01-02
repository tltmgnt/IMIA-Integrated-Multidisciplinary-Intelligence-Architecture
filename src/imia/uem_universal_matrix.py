"""Validated open-world UEM-Ω event taxonomy and lifecycle contracts.

This module is an additive overlay: it does not allocate canonical E### IDs
or claim exhaustive eventuality coverage.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

MATRIX_PATH = Path(__file__).resolve().parents[2] / "docs" / "assurance" / "UEM_OMEGA_UNIVERSAL_EVENT_MATRIX_V2.json"
EXPECTED = {"domains": 30, "event_classes": 10, "behaviors": 20, "intelligence_engines": 16}
OBSERVATION_STATUSES = {"PREDICTED", "HYPOTHESIZED", "OBSERVED", "UNKNOWN"}
LIFECYCLE_STATES = {"DETECTED", "CLASSIFIED", "VALIDATED", "HYPOTHESIZED", "CONFIRMED", "RESPONDING", "RECOVERED", "VERIFIED", "ESCALATED", "UNKNOWN", "CLOSED"}
SEVERITIES = {f"S{i}" for i in range(6)}
TRANSITIONS = {
    "DETECTED": {"CLASSIFIED", "HYPOTHESIZED", "UNKNOWN", "ESCALATED"},
    "CLASSIFIED": {"VALIDATED", "HYPOTHESIZED", "UNKNOWN", "ESCALATED"},
    "VALIDATED": {"CONFIRMED", "HYPOTHESIZED", "RESPONDING", "ESCALATED"},
    "HYPOTHESIZED": {"VALIDATED", "CONFIRMED", "UNKNOWN", "ESCALATED"},
    "CONFIRMED": {"RESPONDING", "ESCALATED"},
    "RESPONDING": {"RECOVERED", "ESCALATED", "UNKNOWN"},
    "RECOVERED": {"VERIFIED", "RESPONDING", "ESCALATED"},
    "VERIFIED": {"CLOSED", "RESPONDING", "ESCALATED"},
    "ESCALATED": {"CLASSIFIED", "VALIDATED", "RESPONDING", "UNKNOWN"},
    "UNKNOWN": {"DETECTED", "CLASSIFIED", "HYPOTHESIZED", "ESCALATED"},
    "CLOSED": {"DETECTED"},
}


class UEMUniversalError(ValueError):
    """Invalid universal event taxonomy or event lifecycle record."""


def load_universal_matrix(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path is not None else MATRIX_PATH
    try:
        matrix = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UEMUniversalError(f"cannot load universal event matrix: {exc}") from exc
    validate_universal_matrix(matrix)
    return matrix


def _validate_catalog_rows(matrix: Mapping[str, Any], field: str, prefix: str, count: int) -> None:
    rows = matrix.get(field)
    if not isinstance(rows, list) or len(rows) != count:
        raise UEMUniversalError(f"{field} must contain exactly {count} rows")
    expected = [f"{prefix}{index:02d}" for index in range(1, count + 1)]
    if any(not isinstance(row, dict) for row in rows):
        raise UEMUniversalError(f"{field} rows must be objects")
    if [row.get("id") for row in rows] != expected:
        raise UEMUniversalError(f"{field} identifiers must be ordered {expected[0]}..{expected[-1]}")
    labels = [row.get("label") for row in rows]
    if any(not isinstance(label, str) or not label.strip() for label in labels):
        raise UEMUniversalError(f"{field} labels must be non-empty strings")
    if len(set(labels)) != len(labels):
        raise UEMUniversalError(f"{field} labels must be unique")


def validate_universal_matrix(matrix: Mapping[str, Any]) -> None:
    if not isinstance(matrix, Mapping) or matrix.get("schema_version") != "imia.uem_omega.universal_event_matrix.v2":
        raise UEMUniversalError("unsupported universal event matrix schema")
    if matrix.get("authority") != "EXTENSIBLE_DISCOVERY_TAXONOMY_NOT_CANONICAL_EVENT_CATALOG":
        raise UEMUniversalError("universal matrix authority boundary is missing")
    for field, count in EXPECTED.items():
        prefix = {"domains": "D", "event_classes": "C", "behaviors": "B", "intelligence_engines": "E"}[field]
        _validate_catalog_rows(matrix, field, prefix, count)
    if set(matrix.get("observation_statuses", [])) != OBSERVATION_STATUSES:
        raise UEMUniversalError("observation status vocabulary is incomplete")
    if set(matrix.get("lifecycle_states", [])) != LIFECYCLE_STATES:
        raise UEMUniversalError("lifecycle state vocabulary is incomplete")
    if set(matrix.get("severity_levels", [])) != SEVERITIES:
        raise UEMUniversalError("severity vocabulary must be S0..S5")
    crosswalk = matrix.get("tga_crosswalk")
    if not isinstance(crosswalk, Mapping) or set(crosswalk) != {"Gs", "Gc", "Gd", "Gk", "Ge"}:
        raise UEMUniversalError("TGA crosswalk must define all five dimensions")
    class_ids = {row["id"] for row in matrix["event_classes"]}
    for dimension, mapped in crosswalk.items():
        if not isinstance(mapped, list) or not mapped or len(mapped) != len(set(mapped)) or not set(mapped) <= class_ids:
            raise UEMUniversalError(f"invalid TGA event-class mapping for {dimension}")


def validate_event_record(record: Mapping[str, Any], matrix: Mapping[str, Any] | None = None) -> None:
    taxonomy = matrix if matrix is not None else load_universal_matrix()
    validate_universal_matrix(taxonomy)
    if not isinstance(record, Mapping):
        raise UEMUniversalError("event record must be an object")
    required = ("event_id", "taxonomy_version", "domain_id", "class_id", "behavior_ids",
                "observation_status", "lifecycle_state", "severity", "raw_observation",
                "provenance_refs", "evidence_refs")
    missing = [key for key in required if key not in record]
    if missing:
        raise UEMUniversalError(f"event record missing fields: {', '.join(missing)}")
    if not isinstance(record["event_id"], str) or not record["event_id"].strip() or record["event_id"].startswith("E"):
        raise UEMUniversalError("event_id must be a non-empty UEM candidate ID, not a canonical E### ID")
    if record["taxonomy_version"] != taxonomy["version"]:
        raise UEMUniversalError("event record taxonomy version does not match loaded taxonomy")
    domains = {row["id"] for row in taxonomy["domains"]}
    classes = {row["id"] for row in taxonomy["event_classes"]}
    behaviors = {row["id"] for row in taxonomy["behaviors"]}
    if record["domain_id"] not in domains or record["class_id"] not in classes:
        raise UEMUniversalError("event record references an unknown domain or event class")
    if not isinstance(record["behavior_ids"], list) or not record["behavior_ids"] or len(set(record["behavior_ids"])) != len(record["behavior_ids"]) or not set(record["behavior_ids"]) <= behaviors:
        raise UEMUniversalError("behavior_ids must be a non-empty unique list of known behavior IDs")
    if record["observation_status"] not in OBSERVATION_STATUSES or record["lifecycle_state"] not in LIFECYCLE_STATES:
        raise UEMUniversalError("unknown observation status or lifecycle state")
    if record["severity"] not in SEVERITIES:
        raise UEMUniversalError("severity must be S0..S5")
    if not isinstance(record["raw_observation"], str) or not record["raw_observation"].strip():
        raise UEMUniversalError("raw_observation must preserve a non-empty source observation")
    for key in ("provenance_refs", "evidence_refs"):
        value = record[key]
        if not isinstance(value, list) or any(not isinstance(ref, str) or not ref.strip() for ref in value) or len(value) != len(set(value)):
            raise UEMUniversalError(f"{key} must be a list of unique non-empty references")
    state = record["lifecycle_state"]
    if state in {"VALIDATED", "CONFIRMED", "VERIFIED", "CLOSED"} and not record["evidence_refs"]:
        raise UEMUniversalError(f"{state} requires evidence references")
    if state == "CLOSED" and record.get("independent_verification") is not True:
        raise UEMUniversalError("CLOSED requires independent_verification=true")
    if state == "UNKNOWN" and not (isinstance(record.get("unknown_reason"), str) and record["unknown_reason"].strip()):
        raise UEMUniversalError("UNKNOWN requires an explicit unknown_reason")
    if record["observation_status"] == "PREDICTED" and state in {"CONFIRMED", "VERIFIED", "CLOSED"} and not record.get("observed_at"):
        raise UEMUniversalError("predicted events need observed_at before confirmation or closure")


def validate_transition(current: str, proposed: str) -> None:
    if current not in TRANSITIONS or proposed not in TRANSITIONS[current]:
        raise UEMUniversalError(f"invalid UEM lifecycle transition: {current!r} -> {proposed!r}")
