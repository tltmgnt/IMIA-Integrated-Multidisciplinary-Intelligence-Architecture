import pytest

from imia.contracts import Constraint, Node, ScientificSystem
from imia.research_event_store import ResearchEventStore
from imia.tga_adapters import scientific_system_to_envelope
from imia.tga_attestation_lifecycle import (
    ATTESTATION_INVALIDATED,
    ATTESTATION_RECORDED,
    ATTESTATION_REVALIDATED,
    record_tga_attestation,
    revalidate_tga_attestation,
)


def _envelope(revision=0):
    system = ScientificSystem(
        "lifecycle-state",
        "Lifecycle state",
        "synthetic",
        nodes=[Node("n1", "Component")],
        constraints=[Constraint("c1", "temperature remains bounded", "unknown")],
    )
    return scientific_system_to_envelope(system, revision=revision)["envelope"]


def test_record_and_revalidate_append_without_rewriting_history(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    recorded = record_tga_attestation(
        store, "tga-session", _envelope(), actor="reviewer",
        rationale="Initial integrity check",
    )
    assert recorded["event_type"] == ATTESTATION_RECORDED
    before = store.read_events("tga-session")

    revalidated = revalidate_tga_attestation(
        store, "tga-session", 0, _envelope(), actor="reviewer",
        rationale="Recheck unchanged state",
    )
    after = store.read_events("tga-session")

    assert revalidated["event_type"] == ATTESTATION_REVALIDATED
    assert revalidated["payload"]["valid"] is True
    assert after[0] == before[0]
    assert len(after) == 2
    assert after[1]["previous_digest"] == after[0]["event_digest"]
    assert store.verify("tga-session")["valid"] is True


def test_changed_state_appends_invalidation_and_preserves_original(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    recorded = record_tga_attestation(
        store, "tga-session", _envelope(), actor="reviewer",
        rationale="Initial integrity check",
    )
    original = dict(recorded)

    invalidated = revalidate_tga_attestation(
        store, "tga-session", 0, _envelope(revision=1), actor="reviewer",
        rationale="Revision changed",
    )
    history = store.read_events("tga-session")

    assert invalidated["event_type"] == ATTESTATION_INVALIDATED
    assert invalidated["payload"]["status"] == "INVALID"
    assert history[0] == original
    assert history[1]["payload"]["attestation_event_digest"] == original["event_digest"]


def test_adapter_version_drift_invalidates_without_deleting_attestation(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    record_tga_attestation(
        store, "tga-session", _envelope(), actor="reviewer",
        rationale="Initial integrity check",
    )
    invalidated = revalidate_tga_attestation(
        store, "tga-session", 0, _envelope(), actor="reviewer",
        rationale="Adapter upgrade check", expected_adapter_version="2.0.0",
    )
    assert invalidated["event_type"] == ATTESTATION_INVALIDATED
    assert invalidated["payload"]["status"] == "STALE"
    assert len(store.read_events("tga-session")) == 2


def test_revalidation_requires_reference_to_attestation_record(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    record_tga_attestation(
        store, "tga-session", _envelope(), actor="reviewer",
        rationale="Initial integrity check",
    )
    revalidate_tga_attestation(
        store, "tga-session", 0, _envelope(), actor="reviewer",
        rationale="Create a later lifecycle event",
    )
    with pytest.raises(ValueError, match="not a TGA attestation record"):
        revalidate_tga_attestation(
            store, "tga-session", 1, _envelope(), actor="reviewer",
            rationale="Cannot revalidate a lifecycle event",
        )
    with pytest.raises(ValueError, match="does not identify"):
        revalidate_tga_attestation(
            store, "tga-session", 5, _envelope(), actor="reviewer",
            rationale="Out-of-range reference",
        )


@pytest.mark.parametrize("actor,rationale", [("", "reason"), ("actor", "")])
def test_record_requires_audit_context(tmp_path, actor, rationale):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(ValueError):
        record_tga_attestation(
            store, "tga-session", _envelope(), actor=actor, rationale=rationale,
        )

def test_revalidation_invalidates_inconsistent_native_projection(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    record_tga_attestation(
        store, "tga-session", _envelope(), actor="reviewer",
        rationale="Initial integrity check",
    )
    changed = _envelope()
    changed["nodes"][0]["attributes"]["label"] = "tampered"
    invalidated = revalidate_tga_attestation(
        store, "tga-session", 0, changed, actor="reviewer",
        rationale="Projection consistency check",
    )
    assert invalidated["event_type"] == ATTESTATION_INVALIDATED
    assert invalidated["payload"]["status"] == "INVALID"
