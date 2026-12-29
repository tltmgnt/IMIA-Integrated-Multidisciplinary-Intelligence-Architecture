import hashlib
from copy import deepcopy
from datetime import datetime, timezone

import pytest

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.eventuality_ingest import persist_assessment, request_evidence_review
from imia.proof_registry import Claim, ProofRegistry
from imia.research_event_store import ResearchEventIntegrityError, ResearchEventStore, event_digest


SOURCE_BYTES = b"p cnf 2 1\n1 -2 0\n"


def report():
    return {
        "schema": "imia-cnf-eventuality-assessment-v1",
        "status": "ASSESSED",
        "input_sha256": hashlib.sha256(SOURCE_BYTES).hexdigest(),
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
    appended = persist_assessment(store, "session-1", report(), source_bytes=SOURCE_BYTES, occurred_at="2026-12-28T00:00:00Z")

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
    first = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
    second = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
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
        persist_assessment(store, "s", invalid, source_bytes=SOURCE_BYTES)
    assert store.read_events("s") == []


def test_append_failure_preserves_existing_history(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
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


def review_registry():
    proof = ProofRegistry(claims=[
        Claim("claim-1", "A bounded SAT experiment claim", "UNDER_REVIEW",
              evidence_ids=("ev-1",), provenance=("source:review-fixture",))
    ])
    registry = CampaignEvidenceRegistry(proof)
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-1", source_id="fixture-source",
        locator="https://example.invalid/artifact.json",
        evidence_type="computational-output",
        collected_at=datetime.now(timezone.utc).isoformat(),
        method="independent-artifact-ingestion",
        description="Synthetic test artifact; not proof of a mathematical claim",
    ))
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-2", source_id="unlinked-fixture-source",
        locator="https://example.invalid/unlinked.json",
        evidence_type="computational-output",
        collected_at=datetime.now(timezone.utc).isoformat(),
        method="separate-artifact-ingestion",
        description="Registered but intentionally not linked to claim-1",
    ))
    return registry


def test_review_request_resolves_registered_claim_linked_evidence_without_transition(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    assessment = persist_assessment(store, "review-session", report(), source_bytes=SOURCE_BYTES)
    registry = review_registry()
    before = registry.proof_registry.to_dict()
    request = request_evidence_review(
        store, "review-session", assessment["payload"]["assessment_id"],
        registry, "claim-1", ["ev-1"], requested_by="researcher-1",
        rationale="Request independent review of the registered artifact.",
    )
    payload = request["payload"]
    assert request["event_type"] == "CNF_EVIDENCE_REVIEW_REQUESTED"
    assert payload["assessment_event_digest"] == assessment["event_digest"]
    assert payload["registered_evidence"][0]["evidence_id"] == "ev-1"
    assert payload["registered_evidence"][0]["record_digest"] == registry.resolve_evidence("ev-1").digest()
    assert payload["review_state"] == "REQUESTED"
    assert payload["tect_x_governance"] == "HUMAN_REVIEW_REQUIRED"
    assert payload["claim_state_transition"] == "NONE"
    assert payload["evidence_promotion"] == "NOT_AUTHORIZED"
    assert payload["scientific_truth_established"] is False
    assert registry.proof_registry.to_dict() == before
    assert store.verify("review-session")["valid"] is True


def test_review_request_rejects_unregistered_or_unlinked_evidence_without_write(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    assessment = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
    registry = review_registry()
    with pytest.raises(KeyError, match="unregistered evidence"):
        request_evidence_review(store, "s", assessment["payload"]["assessment_id"],
            registry, "claim-1", ["missing"], requested_by="reviewer", rationale="Review")
    with pytest.raises(ValueError, match="not linked to claim"):
        request_evidence_review(store, "s", assessment["payload"]["assessment_id"],
            registry, "claim-1", ["ev-1", "ev-2"], requested_by="reviewer", rationale="Review")
    assert len(store.read_events("s")) == 1


def test_review_request_rejects_unknown_assessment_and_occurrence(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    assessment = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
    registry = review_registry()
    with pytest.raises(KeyError, match="assessment must resolve"):
        request_evidence_review(store, "s", "missing", registry, "claim-1", ["ev-1"],
            requested_by="reviewer", rationale="Review")
    with pytest.raises(ValueError, match="candidate occurrence IDs"):
        request_evidence_review(store, "s", assessment["payload"]["assessment_id"],
            registry, "claim-1", ["ev-1"], requested_by="reviewer", rationale="Review",
            candidate_occurrence_ids=["not-an-occurrence"])
    assert len(store.read_events("s")) == 1


def test_review_request_rejects_invalid_or_duplicate_evidence_refs(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    assessment = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
    registry = review_registry()
    with pytest.raises(ValueError, match="duplicate evidence"):
        request_evidence_review(store, "s", assessment["payload"]["assessment_id"],
            registry, "claim-1", ["ev-1", "ev-1"], requested_by="reviewer", rationale="Review")
    assert len(store.read_events("s")) == 1


def test_rejected_assessment_cannot_enter_evidence_review_queue(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    rejected = report()
    rejected_bytes = b"p cnf x 1\n1 0\n"
    rejected["status"] = "INPUT_REJECTED"
    rejected["input_sha256"] = hashlib.sha256(rejected_bytes).hexdigest()
    rejected["parse_error"] = "invalid DIMACS input"
    rejected["canonical_sha256"] = None
    rejected["events"] = [{"event_id": "E011", "evidence": ["invalid header"]}]
    assessment = persist_assessment(store, "s", rejected, source_bytes=rejected_bytes)
    with pytest.raises(ValueError, match="successfully assessed"):
        request_evidence_review(
            store, "s", assessment["payload"]["assessment_id"], review_registry(),
            "claim-1", ["ev-1"], requested_by="reviewer", rationale="Review",
        )
    assert len(store.read_events("s")) == 1


def test_explicit_empty_occurrence_selection_is_rejected(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    assessment = persist_assessment(store, "s", report(), source_bytes=SOURCE_BYTES)
    with pytest.raises(ValueError, match="candidate occurrence IDs"):
        request_evidence_review(
            store, "s", assessment["payload"]["assessment_id"], review_registry(),
            "claim-1", ["ev-1"], requested_by="reviewer", rationale="Review",
            candidate_occurrence_ids=[],
        )
    assert len(store.read_events("s")) == 1


@pytest.mark.parametrize("mutation, message", [
    (lambda data: data.update(extra_field="untrusted"), "fields do not match"),
    (lambda data: data.update(canonical_sha256="bad"), "canonical_sha256"),
    (lambda data: data.update(parse_error="unexpected"), "ASSESSED reports"),
    (lambda data: data.update(events=[data["events"][0], data["events"][0]]), "duplicate event candidate"),
    (lambda data: data.update(events=[{"event_id": "E001", "evidence": ["ok"], "status": "SUPPORTED"}]), "exactly event_id and evidence"),
    (lambda data: data.update(events=[{"event_id": "E001", "evidence": ["x" * 4097]}]), "bounded nonempty strings"),
    (lambda data: data.update(events=[{"event_id": "E006", "evidence": ["missing E001"]}]), "must include"),
])
def test_assessment_report_rejects_inconsistent_or_oversized_envelopes(tmp_path, mutation, message):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    invalid = deepcopy(report())
    mutation(invalid)
    with pytest.raises(ValueError, match=message):
        persist_assessment(store, "s", invalid, source_bytes=SOURCE_BYTES)
    assert store.read_events("s") == []


def test_rejected_assessment_requires_parse_error_and_no_canonical_digest(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    invalid = report()
    invalid_bytes = b"p cnf x 1\n1 0\n"
    invalid["status"] = "INPUT_REJECTED"
    invalid["input_sha256"] = hashlib.sha256(invalid_bytes).hexdigest()
    invalid["events"] = [{"event_id": "E011", "evidence": ["invalid header"]}]
    with pytest.raises(ValueError, match="require a parse error"):
        persist_assessment(store, "s", invalid, source_bytes=invalid_bytes)
    invalid["parse_error"] = "invalid DIMACS input"
    invalid["canonical_sha256"] = None
    event = persist_assessment(store, "s", invalid, source_bytes=invalid_bytes)
    assert event["payload"]["assessment_status"] == "INPUT_REJECTED"
    assert store.verify("s")["valid"] is True


def test_evidence_envelope_total_size_is_bounded(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    invalid = report()
    invalid["events"] = [
        {"event_id": f"E{number:03d}", "evidence": ["x" * 4096] * 4}
        for number in range(1, 17)
    ]
    with pytest.raises(ValueError, match="64 KiB"):
        persist_assessment(store, "s", invalid, source_bytes=SOURCE_BYTES)
    assert store.read_events("s") == []


def test_source_digest_must_match_exact_original_bytes_before_write(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    with pytest.raises(ValueError, match="does not match"):
        persist_assessment(
            store, "s", report(), source_bytes=b"p cnf 2 1\n1 2 0\n"
        )
    assert store.read_events("s") == []


def test_source_bytes_type_is_required_and_checked(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    with pytest.raises(TypeError, match="source_bytes"):
        persist_assessment(store, "s", report(), source_bytes="not bytes")
    assert store.read_events("s") == []


def test_idempotency_key_returns_original_event_after_ambiguous_retry(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = persist_assessment(
        store, "s", report(), source_bytes=SOURCE_BYTES,
        occurred_at="2026-12-28T00:00:00Z", idempotency_key="job-42",
    )
    retry = persist_assessment(
        store, "s", report(), source_bytes=SOURCE_BYTES,
        occurred_at="2026-12-28T00:05:00Z", idempotency_key="job-42",
    )
    assert retry == first
    assert first["payload"]["idempotency_key_sha256"] == hashlib.sha256(b"job-42").hexdigest()
    assert "job-42" not in repr(first)
    assert len(store.read_events("s")) == 1
    assert store.verify("s")["valid"] is True


def test_idempotency_key_reuse_with_changed_content_fails_without_append(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = persist_assessment(
        store, "s", report(), source_bytes=SOURCE_BYTES, idempotency_key="job-42",
    )
    changed = report()
    changed["events"][1]["evidence"] = ["different classifier evidence"]
    with pytest.raises(ValueError, match="different assessment content"):
        persist_assessment(
            store, "s", changed, source_bytes=SOURCE_BYTES, idempotency_key="job-42",
        )
    assert store.read_events("s") == [first]


def test_distinct_idempotency_keys_remain_distinct_attempts(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    first = persist_assessment(
        store, "s", report(), source_bytes=SOURCE_BYTES, idempotency_key="job-42",
    )
    second = persist_assessment(
        store, "s", report(), source_bytes=SOURCE_BYTES, idempotency_key="job-43",
    )
    assert len(store.read_events("s")) == 2
    assert first["payload"]["assessment_id"] != second["payload"]["assessment_id"]


@pytest.mark.parametrize("key", ["", " ", "x" * 257, 7])
def test_invalid_idempotency_key_fails_before_append(tmp_path, key):
    store = ResearchEventStore(tmp_path / "events.sqlite3")
    with pytest.raises(ValueError, match="idempotency_key"):
        persist_assessment(
            store, "s", report(), source_bytes=SOURCE_BYTES, idempotency_key=key,
        )
    assert store.read_events("s") == []


def test_concurrent_same_key_ingest_converges_on_one_retained_event(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier, Lock

    barrier = Barrier(2)
    lock = Lock()

    class SynchronizedStore(ResearchEventStore):
        def __init__(self, database):
            super().__init__(database)
            self.initial_reads = 0

        def read_events(self, session_id):
            with lock:
                self.initial_reads += 1
                synchronize = self.initial_reads <= 2
            if synchronize:
                barrier.wait(timeout=5)
            return super().read_events(session_id)

    store = SynchronizedStore(tmp_path / "events.sqlite3")

    def ingest():
        return persist_assessment(
            store, "s", report(), source_bytes=SOURCE_BYTES,
            idempotency_key="concurrent-job",
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first, second = list(executor.map(lambda _: ingest(), range(2)))

    assert first == second
    assert store.read_events("s") == [first]
    assert store.verify("s")["valid"] is True
