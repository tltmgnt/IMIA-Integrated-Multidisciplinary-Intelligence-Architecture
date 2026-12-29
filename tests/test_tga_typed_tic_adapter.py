import pytest

from imia.contracts import Constraint, Edge, Node, ScientificSystem
from imia.tga_adapters import (
    analyze_tic_with_canonical_gaps,
    create_integrity_attestation,
    envelope_to_scientific_system,
    scientific_system_to_envelope,
    verify_integrity_attestation,
)
from imia.tga_contracts import state_digest, validate_state_envelope


def _systems():
    observed = ScientificSystem(
        "observed", "Observed", "synthetic",
        nodes=[Node("a", "Alpha", kind="component", domain="thermal", attributes={"rank": 1}), Node("b", "Beta")],
        edges=[Edge("a", "b", "transfers_heat", directed=True, attributes={"confidence": 0.8})],
        constraints=[Constraint("c1", "temperature below limit", "unknown")],
        observations=[{"sensor": "s1", "value": 42}],
        assumptions=["steady-state approximation"],
    )
    target = ScientificSystem(
        "target", "Target", "synthetic",
        nodes=[Node("a", "Alpha", kind="component", domain="thermal"), Node("b", "Beta"), Node("c", "Gamma")],
        edges=[Edge("a", "b", "transfers_heat", directed=True), Edge("b", "c", "transfers_heat", directed=False)],
        constraints=[Constraint("c1", "temperature below limit", "satisfied")],
    )
    return observed, target

def test_typed_system_adapter_preserves_direction_relation_and_node_data():
    observed, _ = _systems()
    result = scientific_system_to_envelope(observed, revision=3)
    envelope = result["envelope"]
    assert validate_state_envelope(envelope) == []
    assert envelope["edges"] == [{"source": "a", "target": "b", "relation": "transfers_heat", "directed": True}]
    node = next(item for item in envelope["nodes"] if item["id"] == "a")
    assert node["type"] == "component"
    assert node["attributes"] == {"label": "Alpha", "domain": "thermal", "source_attributes": {"rank": 1}}
    assert envelope["constraints"]["c1"] == {"description": "temperature below limit", "status": "unknown"}
    assert len(envelope["unknowns"]) == 5
    assert any(item["subject"] == "edge-attributes:0" and "confidence" in item["reason"] for item in envelope["unknowns"])
    assert result["lossless"] is True

def test_typed_tic_report_binds_gap_ids_to_both_states():
    observed, target = _systems()
    report = analyze_tic_with_canonical_gaps(observed, target)
    assert report["schema"] == "imia.tga.typed-tic-report.v1"
    assert report["scientific_truth_established"] is False
    assert report["state_bindings"]["observed_digest"] == state_digest(report["adapters"]["observed"]["envelope"])
    assert report["state_bindings"]["target_digest"] == state_digest(report["adapters"]["target"]["envelope"])
    assert report["gaps"]
    for gap in report["gaps"]:
        assert gap["id"].startswith("tga-gap:v1:")
        assert gap["source_gap_id"]

def test_typed_tic_canonical_ids_change_when_state_changes():
    observed, target = _systems()
    first = analyze_tic_with_canonical_gaps(observed, target)
    changed = ScientificSystem.from_dict(observed.to_dict())
    changed.nodes[0].label = "Renamed Alpha"
    second = analyze_tic_with_canonical_gaps(changed, target)
    assert first["state_bindings"]["observed_digest"] != second["state_bindings"]["observed_digest"]
    assert [g["id"] for g in first["gaps"]] != [g["id"] for g in second["gaps"]]

def test_typed_adapter_rejects_invalid_system_and_boolean_revision():
    observed, _ = _systems()
    with pytest.raises(ValueError, match="revision"):
        scientific_system_to_envelope(observed, revision=True)
    observed.edges[0].source = "missing"
    with pytest.raises(ValueError, match="invalid ScientificSystem"):
        scientific_system_to_envelope(observed)

def test_typed_adapter_rejects_non_json_observations():
    observed, _ = _systems()
    observed.observations = [{"measurement": float("nan")}]
    with pytest.raises(ValueError):
        scientific_system_to_envelope(observed)



def test_scientific_system_round_trip_preserves_complete_source_model():
    observed, _ = _systems()
    observed.metadata = {"origin": "test-fixture", "nested": {"version": 2}}
    adapted = scientific_system_to_envelope(observed, revision=7)
    assert adapted["lossless"] is True
    restored = envelope_to_scientific_system(adapted["envelope"])
    assert restored.to_dict() == observed.to_dict()


def test_round_trip_rejects_missing_or_ambiguous_source_snapshot():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    envelope["unknowns"] = [
        item for item in envelope["unknowns"]
        if item["subject"] != "source-scientific-system:v1"
    ]
    with pytest.raises(ValueError, match="exactly one"):
        envelope_to_scientific_system(envelope)


def test_round_trip_rejects_snapshot_state_id_mismatch():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    envelope["state_id"] = "different-id"
    with pytest.raises(ValueError, match="does not match"):
        envelope_to_scientific_system(envelope)


def test_round_trip_rejects_tampered_native_projection():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    envelope["nodes"][0]["attributes"]["label"] = "tampered"
    with pytest.raises(ValueError, match="projection does not match"):
        envelope_to_scientific_system(envelope)


def test_round_trip_rejects_tampered_snapshot_even_if_json_is_valid():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    record = next(
        item for item in envelope["unknowns"]
        if item["subject"] == "source-scientific-system:v1"
    )
    record["reason"] = record["reason"].replace('"Observed"', '"Altered"')
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        envelope_to_scientific_system(envelope)


def test_round_trip_rejects_missing_or_duplicate_snapshot_digest():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    envelope["unknowns"] = [
        item for item in envelope["unknowns"]
        if item["subject"] != "source-scientific-system-sha256:v1"
    ]
    with pytest.raises(ValueError, match="exactly one source snapshot SHA-256"):
        envelope_to_scientific_system(envelope)

    envelope = scientific_system_to_envelope(observed)["envelope"]
    digest = next(
        item for item in envelope["unknowns"]
        if item["subject"] == "source-scientific-system-sha256:v1"
    )
    envelope["unknowns"].append(dict(digest))
    with pytest.raises(ValueError, match="exactly one source snapshot SHA-256"):
        envelope_to_scientific_system(envelope)


def test_round_trip_rejects_tampered_constraint_projection():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    envelope["constraints"]["c1"]["status"] = "satisfied"
    with pytest.raises(ValueError, match="projection does not match"):
        envelope_to_scientific_system(envelope)



def test_integrity_attestation_binds_envelope_and_version_context():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed, revision=4)["envelope"]
    attestation = create_integrity_attestation(envelope)
    result = verify_integrity_attestation(envelope, attestation)
    assert result["valid"] is True
    assert result["status"] == "CONTENT_BOUND_UNAUTHENTICATED"
    assert "unsigned" in result["assurance_boundary"].lower()


def test_integrity_attestation_detects_envelope_mutation():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    attestation = create_integrity_attestation(envelope)
    envelope["revision"] = 2
    result = verify_integrity_attestation(envelope, attestation)
    assert result["status"] == "INVALID"
    assert any("revision" in reason or "state_digest" in reason for reason in result["reasons"])


def test_integrity_attestation_marks_adapter_version_change_stale():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    attestation = create_integrity_attestation(envelope)
    result = verify_integrity_attestation(
        envelope, attestation, expected_adapter_version="2.0.0"
    )
    assert result["status"] == "STALE"
    assert result["valid"] is False


def test_integrity_attestation_rejects_malformed_or_extra_fields():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    attestation = create_integrity_attestation(envelope)
    attestation["trusted"] = True
    result = verify_integrity_attestation(envelope, attestation)
    assert result["status"] == "INVALID"



def test_integrity_attestation_refuses_inconsistent_projection():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    envelope["nodes"][0]["attributes"]["label"] = "tampered"
    with pytest.raises(ValueError, match="projection does not match"):
        create_integrity_attestation(envelope)


def test_integrity_attestation_rejects_invalid_expected_version():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    attestation = create_integrity_attestation(envelope)
    result = verify_integrity_attestation(
        envelope, attestation, expected_adapter_version=""
    )
    assert result["status"] == "INVALID"


def test_round_trip_rejects_wrong_snapshot_digest_value():
    observed, _ = _systems()
    envelope = scientific_system_to_envelope(observed)["envelope"]
    digest = next(
        item for item in envelope["unknowns"]
        if item["subject"] == "source-scientific-system-sha256:v1"
    )
    digest["reason"] = "0" * 64
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        envelope_to_scientific_system(envelope)
