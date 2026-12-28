from copy import deepcopy

import pytest

from imia.eventuality_ingest import persist_assessment
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore, event_digest


def report():
    return {
        "schema": "imia-cnf-eventuality-assessment-v1",
        "status": "ASSESSED",
        "input_sha256": "a" * 64,
        "canonical_sha256": "b" * 64,
        "events": [
            {"event_id": "E001", "evidence": ["variables=2", "clauses=1"]},
            {"event_id": "E006", "evidence": ["clauses_with_duplicate_literals=1"]},
        ],
        "parse_error": None,
        "candidate_only": True,
        "evidence_promotion": "NOT_AUTHORIZED",
    }


def test_rust_assessment_is_appended_to_existing_hash_chained_store(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    appended = persist_assessment(store, "session-1", report(), occurred_at="2026-12-28T00:00:00Z")

    retained = store.read_events("session-1")
    assert retained == [appended]
    assert appended["sequence"] == 0
    assert appended["event_type"] == "CNF_INPUT_ASSESSMENT_RECORDED"
    payload = appended["payload"]
    assert [item["event_id"] for item in payload["candidate_occurrences"]] == ["E001", "E006"]
    assert payload["candidate_only"] is True
    assert payload["campaign_evidence_resolution"] == "PENDING"
    assert payload["tect_x_governance"] == "REVIEW_REQUIRED"
    assert payload["claim_state_transition"] == "NONE"
    assert payload["evidence_promotion"] == "NOT_AUTHORIZED"
    assert store.verify("session-1")["valid"] is True


def test_each_assessment_appends_without_overwriting_prior_occurrences(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = persist_assessment(store, "s", report())
    second = persist_assessment(store, "s", report())
    history = store.read_events("s")
    assert len(history) == 2
    assert history[0] == first
    assert history[1] == second
    assert first["payload"]["assessment_id"] != second["payload"]["assessment_id"]
    assert first["payload"]["candidate_occurrences"][0]["occurrence_id"] != (
        second["payload"]["candidate_occurrences"][0]["occurrence_id"]
    )


@pytest.mark.parametrize("mutation", [
    lambda data: data.update(schema="unknown"),
    lambda data: data.update(candidate_only=False),
    lambda data: data.update(evidence_promotion="AUTHORIZED"),
    lambda data: data.update(input_sha256="not-a-digest"),
    lambda data: data.update(events=[{"event_id": "E021", "evidence": ["bad scope"]}]),
    lambda data: data.update(events=[{"event_id": "E001", "evidence": []}]),
])
def test_untrusted_or_out_of_scope_reports_fail_closed_without_writing(tmp_path, mutation):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    invalid = deepcopy(report())
    mutation(invalid)
    with pytest.raises((TypeError, ValueError)):
        persist_assessment(store, "s", invalid)
    assert store.read_events("s") == []


def test_append_failure_preserves_existing_history(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = persist_assessment(store, "s", report())
    invalid = {
        "sequence": 0,
        "event_type": "BROKEN",
        "payload": {},
        "previous_digest": "0" * 64,
    }
    invalid["event_digest"] = event_digest(invalid)
    with pytest.raises(ResearchEventIntegrityError, match="expected sequence"):
        store.append_event("s", invalid)
    assert store.read_events("s") == [first]
