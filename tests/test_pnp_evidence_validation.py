import copy
import hashlib
import json
from pathlib import Path

from imia.pnp_evidence_validation import validate_pnp_evidence_record


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "research/p-vs-np/P_VS_NP_EVIDENCE_RECORD.schema.json").read_text())
CLAIMS = json.loads((ROOT / "research/p-vs-np/CLAIM_REGISTER.json").read_text())
WORKSPACE = json.loads((ROOT / "research/millennium/p-vs-np.json").read_text())


def make_record():
    statement = CLAIMS["claims"][0]["statement"]
    artifact = b"synthetic test artifact; not mathematical evidence"
    return {
        "schema": "imia.p_vs_np.evidence_record.v1",
        "evidence_id": "PNP-EVIDENCE-TEST-001",
        "claim_id": "PNP-FACT-001",
        "claim_statement": statement,
        "claim_statement_sha256": hashlib.sha256(statement.encode("utf-8")).hexdigest(),
        "branch": "SHARED_FOUNDATION",
        "evidence_class": "COMPUTATIONAL_EXPERIMENT",
        "question": "Does the fixture preserve its recorded digest?",
        "method": "unit-test fixture only",
        "assumptions": ["synthetic test data"],
        "scope": {
            "model": "finite test fixture",
            "encoding": "UTF-8 bytes",
            "quantifiers": "one fixed fixture",
            "restrictions": ["not a complexity-theoretic result"],
            "exclusions": ["no P vs NP implication"],
        },
        "provenance": {
            "artifact_uri": "test://fixture",
            "artifact_sha256": hashlib.sha256(artifact).hexdigest(),
        },
        "result": {
            "outcome": "PASS",
            "interpretation": "The synthetic digest check passed.",
            "expected": "digest matches",
            "observed": "digest matches",
        },
        "limitations": ["Synthetic fixture only; no mathematical claim is established."],
        "record_status": "DRAFT",
    }


def validate(record, **kwargs):
    return validate_pnp_evidence_record(record, SCHEMA, CLAIMS, WORKSPACE, **kwargs)


def test_valid_record_links_exact_claim_and_schema():
    record = make_record()
    assert validate(record, artifact_bytes={"test://fixture": b"synthetic test artifact; not mathematical evidence"}) == []


def test_statement_digest_tampering_is_rejected():
    record = make_record()
    record["claim_statement_sha256"] = "0" * 64
    assert "claim_statement_sha256 mismatch" in validate(record)


def test_statement_must_match_registered_claim_exactly():
    record = make_record()
    record["claim_statement"] += " "
    assert "claim_statement does not exactly match the registered claim" in validate(record)


def test_unknown_claim_is_rejected():
    record = make_record()
    record["claim_id"] = "PNP-CLAIM-DOES-NOT-EXIST"
    assert any("unknown P vs NP claim_id" in item for item in validate(record))


def test_unknown_obligation_is_rejected():
    record = make_record()
    record["obligation_id"] = "missing-obligation"
    assert any("unknown Millennium workspace obligation_id" in item for item in validate(record))


def test_obligation_statement_must_match_linked_claim():
    record = make_record()
    record["obligation_id"] = "p-vs-np-starter-01"
    assert any("does not exactly match the linked obligation" in item for item in validate(record))


def test_artifact_digest_is_recomputed_from_supplied_bytes():
    record = make_record()
    errors = validate(record, artifact_bytes={"test://fixture": b"tampered bytes"})
    assert "provenance artifact_sha256 mismatch" in errors


def test_duplicate_evidence_id_is_rejected():
    record = make_record()
    assert any("duplicate evidence_id" in item for item in validate(
        record, existing_evidence_ids={"PNP-EVIDENCE-TEST-001"}
    ))


def test_validation_does_not_mutate_claim_register_or_promote_claims():
    record = make_record()
    before = copy.deepcopy(CLAIMS)
    validate(record, artifact_bytes={"test://fixture": b"synthetic test artifact; not mathematical evidence"})
    assert CLAIMS == before
    assert CLAIMS["claims"][0]["epistemic_state"] == "SUPPORTED"


def test_schema_rejects_unknown_fields():
    record = make_record()
    record["automatic_promotion"] = True
    assert any("schema validation" in item for item in validate(record))
