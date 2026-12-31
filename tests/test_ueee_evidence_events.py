import hashlib

import pytest

from imia.millennium_artifact_store import ingest_artifact_file
from imia.research_event_store import ResearchEventStore
from imia.ueee_evidence_events import (
    EvidenceEventError,
    evaluate_evidence_reproducibility,
)


CONTEXT = {
    "experiment_id": "experiment-1",
    "source_component": "test-fixture",
    "source_commit": "a" * 40,
    "observed_at": "2026-12-31T10:00:00Z",
}


def _artifact(tmp_path, artifact_id="a1", payload=b"evidence"):
    source = tmp_path / f"{artifact_id}.bin"
    source.write_bytes(payload)
    return ingest_artifact_file(
        source, tmp_path / "objects", artifact_id=artifact_id, kind="fixture",
        source_url=f"https://example.org/{artifact_id}",
        source_revision="git:" + "a" * 40, media_type="application/octet-stream",
    )


def _evaluate(**kwargs):
    defaults = {
        "context": CONTEXT,
        "required_artifact_ids": [],
        "artifact_manifests": [],
        "artifact_store_dir": ".",
    }
    defaults.update(kwargs)
    return evaluate_evidence_reproducibility(**defaults)


def test_e081_requires_complete_artifact_set_and_verifies_each_digest(tmp_path):
    first = _artifact(tmp_path, "one")
    second = _artifact(tmp_path, "two")
    result = _evaluate(
        required_artifact_ids=["one", "two"],
        artifact_manifests=[first, second],
        artifact_store_dir=tmp_path / "objects",
    )
    assert result["verified_artifact_ids"] == ["one", "two"]
    assert result["events"][0]["event_id"] == "E081"
    assert result["events"][0]["disposition"] == "CONTINUE"
    assert result["evidence_promotion"] == "NOT_AUTHORIZED"


def test_e082_missing_artifact_is_distinct_from_retrieval_failure(tmp_path):
    result = _evaluate(required_artifact_ids=["missing"], artifact_store_dir=tmp_path)
    assert [e["event_id"] for e in result["events"]] == ["E082"]
    assert result["events"][0]["details"]["digest"] is None


def test_e083_digest_mismatch_preserves_expected_and_actual_values(tmp_path):
    manifest = _artifact(tmp_path, "damaged", b"original")
    object_path = tmp_path / "objects" / "sha256" / manifest["sha256"][:2] / manifest["sha256"]
    object_path.write_bytes(b"modified")
    result = _evaluate(
        required_artifact_ids=["damaged"], artifact_manifests=[manifest],
        artifact_store_dir=tmp_path / "objects",
    )
    mismatch = next(e for e in result["events"] if e["event_id"] == "E083")
    assert mismatch["details"]["expected_sha256"] == manifest["sha256"]
    assert mismatch["details"]["actual_sha256"] != manifest["sha256"]


def test_e084_preserves_inaccessible_uri_without_claiming_absence(tmp_path):
    result = _evaluate(
        required_artifact_ids=["remote"],
        retrieval_failures={"remote": {
            "uri": "https://example.org/remote", "attempt_count": 2,
            "transport_status": "TIMEOUT", "diagnostic": "bounded retry exhausted",
        }},
        artifact_store_dir=tmp_path,
    )
    event = result["events"][0]
    assert event["event_id"] == "E084"
    assert event["details"]["origin_absence_inferred"] is False
    assert event["details"]["uri"] == "https://example.org/remote"


def test_e085_origin_authenticity_is_independent_of_byte_integrity(tmp_path):
    manifest = _artifact(tmp_path)
    result = _evaluate(
        required_artifact_ids=["a1"], artifact_manifests=[manifest],
        artifact_store_dir=tmp_path / "objects",
        origin_assessments={"a1": "UNKNOWN"},
    )
    event = next(e for e in result["events"] if e["event_id"] == "E085")
    assert event["details"]["byte_integrity_assessed_separately"] is True
    assert event["details"]["authenticity_established"] is False


def test_e086_flags_nonmonotonic_or_timezone_naive_timestamps():
    result = _evaluate(chronology=[
        "2026-12-31T10:02:00Z", "2026-12-31T10:01:00Z",
    ])
    assert any(e["event_id"] == "E086" for e in result["events"])
    naive = _evaluate(chronology=["2026-12-31T10:00:00"])
    assert any(e["event_id"] == "E086" for e in naive["events"])


def test_e087_reports_missing_machine_metadata_fields():
    result = _evaluate(
        environment_metadata={"os": "Linux"},
        required_environment_fields=["os", "architecture", "runtime"],
    )
    event = next(e for e in result["events"] if e["event_id"] == "E087")
    assert event["details"]["missing_environment_fields"] == ["architecture", "runtime"]


def test_e088_requires_retained_dependency_lock_when_profile_requires_it():
    result = _evaluate(dependency_lock_required=True)
    event = next(e for e in result["events"] if e["event_id"] == "E088")
    assert event["details"]["reproducibility_limited"] is True
    present = _evaluate(dependency_lock_required=True, lock_artifacts={"requirements.lock": b"x"})
    assert present["dependency_lock_manifest"]["requirements.lock"]["sha256"] == hashlib.sha256(b"x").hexdigest()
    assert not any(e["event_id"] == "E088" for e in present["events"])


@pytest.mark.parametrize("seed,rng_digest", [(None, None), (0, None), (None, "b" * 64)])
def test_e089_requires_seed_or_rng_state_only_for_stochastic_runs(seed, rng_digest):
    missing = _evaluate(stochastic_execution=True)
    assert any(e["event_id"] == "E089" for e in missing["events"])
    present = _evaluate(stochastic_execution=True, random_seed=seed, rng_state_digest=rng_digest)
    if seed == 0 or rng_digest:
        assert not any(e["event_id"] == "E089" for e in present["events"])
    deterministic = _evaluate(stochastic_execution=False)
    assert not any(e["event_id"] == "E089" for e in deterministic["events"])


def test_event_records_append_to_existing_research_event_store_without_promotion(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    result = _evaluate(
        event_store=store, session_id="session-1",
        required_artifact_ids=["missing"],
    )
    records = store.read_events("session-1")
    assert len(records) == 1
    assert records[0]["event_type"] == "UEEE_E082"
    assert records[0]["payload"]["evidence_promotion"] == "NOT_AUTHORIZED"
    assert result["claim_state_transition"] == "NONE"


def test_invalid_or_unbound_context_fails_closed():
    with pytest.raises(EvidenceEventError):
        _evaluate(context={**CONTEXT, "source_commit": "main"})
    with pytest.raises(EvidenceEventError):
        _evaluate(context={**CONTEXT, "observed_at": "2026-12-31T10:00:00"})



def test_missing_artifact_does_not_also_emit_untrusted_origin_event(tmp_path):
    result = _evaluate(
        required_artifact_ids=["missing"],
        artifact_store_dir=tmp_path,
    )
    assert [event["event_id"] for event in result["events"]] == ["E082"]


def test_e085_rejects_unknown_origin_assessment_vocabulary(tmp_path):
    manifest = _artifact(tmp_path)
    with pytest.raises(EvidenceEventError, match="origin assessment"):
        _evaluate(
            required_artifact_ids=["a1"], artifact_manifests=[manifest],
            artifact_store_dir=tmp_path / "objects",
            origin_assessments={"a1": "MAYBE"},
        )
