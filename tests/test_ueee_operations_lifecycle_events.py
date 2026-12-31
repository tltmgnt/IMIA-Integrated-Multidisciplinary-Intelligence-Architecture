from concurrent.futures import ThreadPoolExecutor

import pytest

from imia.research_event_store import ResearchEventStore
from imia.ueee_operations_lifecycle_events import (
    OperationsLifecycleEvidenceError,
    record_operations_lifecycle_event,
)

CTX = {
    "experiment_id": "exp-ops-1",
    "source_component": "operations-controller",
    "source_commit": "a" * 40,
}
BASE = {
    "observation_id": "ops-observation-1",
    "observed_at": "2026-12-31T10:00:00Z",
    "source_component": "lifecycle-monitor",
    "diagnostic": "bounded operations lifecycle observation",
    "raw_evidence_artifact_id": "artifact:ops-raw-1",
    "scope": "one experiment/session",
}
CASES = [
    ("E145", {"idempotency_key": "key-1", "input_sha256": "b" * 64}, "DEDUPLICATE"),
    ("E146", {"idempotency_key": "key-1", "input_sha256": "b" * 64, "conflicting_input_sha256": "c" * 64}, "REJECT"),
    ("E147", {"record_id": "record-1", "expected_version": 2, "observed_version": 3}, "CONFLICT"),
    ("E148", {"transaction_id": "tx-1", "write_phase": "second_insert", "rollback_result": "ROLLED_BACK"}, "RECOVERY"),
    ("E149", {"execution_id": "exec-1", "checkpoint_id": "checkpoint-1", "recovery_result": "PARTIAL"}, "RECOVERY"),
    ("E150", {"storage_target": "research.sqlite3", "retry_policy": "SAFE_IDEMPOTENT", "retry_attempt": 1}, "PENDING"),
    ("E151", {"storage_target": "artifact-store", "quota_limit_bytes": 100, "usage_bytes": 101}, "RESOURCE_LIMIT"),
    ("E152", {"evidence_record_id": "evidence-1", "expected_sha256": "b" * 64, "observed_sha256": "c" * 64}, "RECOVERY"),
    ("E153", {"cancellation_reason": "operator requested stop", "partial_evidence_artifact_id": "partial-1"}, "CANCELLED"),
    ("E154", {"superseded_by_experiment_id": "exp-ops-2", "lineage_reference": "event:prior-1"}, "SUPERSEDED"),
    ("E155", {"research_branch_id": "branch-1", "unresolved_gaps": ["gap-b", "gap-a"]}, "ARCHIVED"),
    ("E156", {"verifier_id": "verifier-1", "prior_verifier_version": "1.0", "new_verifier_version": "2.0", "revalidation_scope": "artifact-set-1"}, "REVALIDATION"),
    ("E157", {"schema_id": "event-record", "source_schema_version": "1", "target_schema_version": "2", "compatibility_result": "PASS"}, "MIGRATION"),
    ("E158", {"claim_reference": "claim-1", "invalid_evidence_record_id": "evidence-2", "invalidity_reason": "source digest mismatch"}, "REASSESS"),
    ("E159", {"retention_policy_id": "policy-1", "retention_decision": "ARCHIVE", "authorization_reference": "approval-1"}, "GOVERNED"),
    ("E160", {"incident_id": "incident-1", "recovery_diagnostic": "restore verification failed", "dependent_claims": ["claim-2", "claim-1"]}, "BLOCKED"),
]


@pytest.mark.parametrize("event_id,extra,disposition", CASES)
def test_catalogued_operations_events_preserve_disposition(event_id, extra, disposition):
    result = record_operations_lifecycle_event(
        event_id=event_id, context=CTX, observation={**BASE, **extra}
    )
    assert result["event"]["disposition"] == disposition
    assert result["event"]["claim_state_transition"] == "NONE"
    assert result["event"]["scientific_truth_established"] is False
    assert result["event"]["raw_evidence_preserved_by_reference"] is True


def test_e145_same_key_and_input_is_idempotent(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    args = {
        "event_id": "E145", "context": CTX,
        "observation": {**BASE, **dict(CASES[0][1])},
        "event_store": store, "session_id": "ops",
    }
    first = record_operations_lifecycle_event(**args)
    replay = record_operations_lifecycle_event(
        **{**args, "observation": {**BASE, "observation_id": "second-observation", **dict(CASES[0][1])}}
    )
    assert first["persisted"] is True
    assert first["idempotent_replay"] is False
    assert replay["idempotent_replay"] is True
    assert len(store.read_events("ops")) == 1


def test_e145_concurrent_replays_append_exactly_once(tmp_path):
    database = tmp_path / "events.sqlite"
    store = ResearchEventStore(database)

    def submit(index):
        return record_operations_lifecycle_event(
            event_id="E145",
            context=CTX,
            observation={
                **BASE,
                "observation_id": f"concurrent-observation-{index}",
                **dict(CASES[0][1]),
            },
            event_store=store,
            session_id="ops",
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(submit, range(8)))

    assert sum(not result["idempotent_replay"] for result in results) == 1
    assert sum(result["idempotent_replay"] for result in results) == 7
    assert len(store.read_events("ops")) == 1
    assert store.verify("ops")["valid"] is True


def test_distinct_concurrent_observations_receive_contiguous_sequences(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")

    def submit(index):
        extra = {
            "record_id": f"record-{index}",
            "expected_version": index,
            "observed_version": index + 1,
        }
        return record_operations_lifecycle_event(
            event_id="E147",
            context=CTX,
            observation={
                **BASE,
                "observation_id": f"concurrent-version-{index}",
                **extra,
            },
            event_store=store,
            session_id="ops",
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(submit, range(8)))

    events = store.read_events("ops")
    assert len(events) == 8
    assert [event["sequence"] for event in events] == list(range(8))
    assert store.verify("ops")["valid"] is True


def test_e145_idempotency_survives_store_restart(tmp_path):
    database = tmp_path / "events.sqlite"
    first_store = ResearchEventStore(database)
    first = record_operations_lifecycle_event(
        event_id="E145",
        context=CTX,
        observation={**BASE, **dict(CASES[0][1])},
        event_store=first_store,
        session_id="ops",
    )
    restarted_store = ResearchEventStore(database)
    replay = record_operations_lifecycle_event(
        event_id="E145",
        context=CTX,
        observation={
            **BASE,
            "observation_id": "after-restart",
            **dict(CASES[0][1]),
        },
        event_store=restarted_store,
        session_id="ops",
    )

    assert first["idempotent_replay"] is False
    assert replay["idempotent_replay"] is True
    assert len(restarted_store.read_events("ops")) == 1


def test_e146_requires_prior_e145_and_persists_collision(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    record_operations_lifecycle_event(
        event_id="E145", context=CTX, observation={**BASE, **dict(CASES[0][1])},
        event_store=store, session_id="ops",
    )
    result = record_operations_lifecycle_event(
        event_id="E146", context=CTX,
        observation={**BASE, "observation_id": "collision-1", **dict(CASES[1][1])},
        event_store=store, session_id="ops",
    )
    assert result["event"]["disposition"] == "REJECT"
    assert result["event"]["dependent_promotion"] == "BLOCKED"
    assert [event["event_type"] for event in store.read_events("ops")] == [
        "UEEE_E145", "UEEE_E146"
    ]


def test_e145_reused_key_with_different_input_requires_e146(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    record_operations_lifecycle_event(
        event_id="E145", context=CTX, observation={**BASE, **dict(CASES[0][1])},
        event_store=store, session_id="ops",
    )
    with pytest.raises(OperationsLifecycleEvidenceError, match="record E146"):
        record_operations_lifecycle_event(
            event_id="E145", context=CTX,
            observation={**BASE, "observation_id": "new-id", **dict(CASES[0][1]), "input_sha256": "d" * 64},
            event_store=store, session_id="ops",
        )


@pytest.mark.parametrize(
    "event_id,extra,match",
    [
        ("E146", {"idempotency_key": "k", "input_sha256": "a" * 64, "conflicting_input_sha256": "a" * 64}, "different input digests"),
        ("E147", {"record_id": "r", "expected_version": 2, "observed_version": 2}, "version mismatch"),
        ("E151", {"storage_target": "s", "quota_limit_bytes": 10, "usage_bytes": 10}, "above the declared quota"),
        ("E152", {"evidence_record_id": "e", "expected_sha256": "a" * 64, "observed_sha256": "a" * 64}, "requires a digest mismatch"),
        ("E156", {"verifier_id": "v", "prior_verifier_version": "1", "new_verifier_version": "1", "revalidation_scope": "all"}, "distinct versions"),
        ("E157", {"schema_id": "s", "source_schema_version": "1", "target_schema_version": "1", "compatibility_result": "PASS"}, "distinct versions"),
    ],
)
def test_inconsistent_event_facts_are_rejected(event_id, extra, match):
    with pytest.raises(OperationsLifecycleEvidenceError, match=match):
        record_operations_lifecycle_event(
            event_id=event_id, context=CTX, observation={**BASE, **extra}
        )


def test_orphan_event_is_blocked():
    result = record_operations_lifecycle_event(
        event_id="E160",
        observation={**BASE, **dict(CASES[-1][1])},
    )
    assert result["event"]["orphan_event"] is True
    assert result["event"]["disposition"] == "BLOCKED"
    assert result["event"]["dependent_promotion"] == "BLOCKED"


def test_e159_never_executes_retention_deletion():
    result = record_operations_lifecycle_event(
        event_id="E159", context=CTX, observation={**BASE, **dict(CASES[-2][1])}
    )
    details = result["event"]["details"]
    assert details["destructive_action_executed"] is False
    assert details["retention_execution"] == "AUTHORIZATION_AND_HOST_EXECUTION_REQUIRED"


def test_e160_blocks_dependent_claims_and_preserves_incident(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    result = record_operations_lifecycle_event(
        event_id="E160", context=CTX,
        observation={**BASE, **dict(CASES[-1][1])},
        event_store=store, session_id="ops",
    )
    assert result["event"]["details"]["dependent_claims_blocked"] is True
    assert result["event"]["dependent_promotion"] == "BLOCKED"
    assert len(store.read_events("ops")) == 1


def test_unknown_event_id_rejected():
    with pytest.raises(OperationsLifecycleEvidenceError, match="E145 through E160"):
        record_operations_lifecycle_event(event_id="E144", observation=BASE)
