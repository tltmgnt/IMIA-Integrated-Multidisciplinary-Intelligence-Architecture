import pytest
from imia.research_event_store import ResearchEventStore
from imia.ueee_adversarial_events import AdversarialEvidenceError, record_adversarial_event

CTX={"experiment_id":"exp-1","source_component":"fuzzer","source_commit":"a"*40}
BASE={"observation_id":"obs-1","observed_at":"2026-12-31T10:00:00Z",
      "source_component":"parser","diagnostic":"rejected safely",
      "raw_evidence_artifact_id":"artifact:raw-1","input_sha256":"b"*64}

@pytest.mark.parametrize("event_id,extra,disposition",[
("E111",{"rejection_reason":"invalid literal"},"REJECT"),
("E112",{"configured_limit":10,"observed_size":11},"RESOURCE_LIMIT"),
("E113",{"operation":"add","left_operand":1,"right_operand":2,"bit_width":8},"REJECT"),
("E114",{"memory_limit_bytes":100,"peak_memory_bytes":120},"RESOURCE_LIMIT"),
("E115",{"parser_resource_limit":"max 1MiB"},"REJECT"),
("E116",{"untrusted_path":"../../etc/passwd"},"REJECT"),
("E117",{"expected_sha256":"c"*64,"actual_sha256":"d"*64},"REJECT"),
("E118",{"race_detection_evidence":"inode changed"},"REVIEW"),
("E119",{"dependency_identity":"pkg-x","pinned_version":"1.2.3"},"QUARANTINE"),
("E120",{"requested_permission":"contents:write","granted_permission":"contents:read"},"BLOCKED"),
("E121",{"secret_type":"api-token"},"SECURITY_INCIDENT"),
("E122",{"verifier_path":"src/verifier.rs","review_reference":"review-1"},"BLOCKED"),
("E123",{"test_case_artifact_id":"crash-1"},"REPAIR"),
("E124",{"test_case_artifact_id":"case-1","minimized_counterexample_artifact_id":"min-1"},"RED_TEAM"),
("E125",{"test_case_artifact_id":"case-2","test_expectation":"reject","observed_result":"accept"},"REVIEW"),
])
def test_catalogued_event_dispositions(event_id,extra,disposition):
    result=record_adversarial_event(event_id=event_id,context=CTX,observation={**BASE,**extra})
    assert result["event"]["disposition"]==disposition
    assert result["event"]["claim_state_transition"]=="NONE"

def test_missing_context_creates_orphan_and_blocks_promotion():
    result=record_adversarial_event(event_id="E111",observation={**BASE,"rejection_reason":"bad CNF"})
    assert result["event"]["orphan_event"] is True
    assert result["event"]["disposition"]=="BLOCKED"
    assert result["event"]["dependent_promotion"]=="BLOCKED"

def test_secret_value_is_never_recorded():
    result=record_adversarial_event(event_id="E121",context=CTX,
        observation={**BASE,"secret_type":"token","secret_value":"DO_NOT_STORE"})
    assert "secret_value" not in str(result["event"])
    assert result["event"]["details"]["credential_material_captured"] is False

def test_e117_requires_digest_mismatch():
    with pytest.raises(AdversarialEvidenceError):
        record_adversarial_event(event_id="E117",context=CTX,
            observation={**BASE,"expected_sha256":"c"*64,"actual_sha256":"c"*64})

def test_e112_requires_actual_size_over_limit():
    with pytest.raises(AdversarialEvidenceError):
        record_adversarial_event(event_id="E112",context=CTX,
            observation={**BASE,"configured_limit":10,"observed_size":10})

def test_timezone_is_mandatory():
    with pytest.raises(AdversarialEvidenceError,match="timezone"):
        record_adversarial_event(event_id="E111",context=CTX,
            observation={**BASE,"observed_at":"2026-12-31T10:00:00","rejection_reason":"bad CNF"})

def test_append_only_and_idempotent(tmp_path):
    store=ResearchEventStore(tmp_path/"events.sqlite")
    args={"event_id":"E123","context":CTX,"observation":{**BASE,"test_case_artifact_id":"crash"},
          "event_store":store,"session_id":"security"}
    first=record_adversarial_event(**args)
    second=record_adversarial_event(**args)
    assert first["persisted"] and not first["idempotent_replay"]
    assert second["idempotent_replay"]
    assert len(store.read_events("security"))==1
