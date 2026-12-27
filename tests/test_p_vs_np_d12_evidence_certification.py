import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/research/P_VS_NP_D12_EVIDENCE_CERTIFICATION.json"
DOC = ROOT / "docs/research/P_VS_NP_D12_EVIDENCE_CERTIFICATION.md"
SCHEMA = ROOT / "schemas/research_evidence_certificate.schema.json"
RUST_MODULE = ROOT / "rust/independent_review/src/certificate.rs"
RUST_BIN = ROOT / "rust/independent_review/src/bin/verify-evidence-certificate.rs"
CARGO = ROOT / "rust/independent_review/Cargo.toml"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_registry_maps_all_six_d11_cases_without_claiming_reproduction():
    data = load(REGISTRY)
    assert len(data["cases"]) == 6
    assert {case["source_case"] for case in data["cases"]} == {
        f"D11-R{i:02d}" for i in range(1, 7)
    }
    assert all(case["status"].startswith("BLOCKED_PENDING_") for case in data["cases"])
    assert data["solution_claim"] is False
    assert data["claim_state"] == "PROPOSED"


def test_certificate_governance_is_fail_closed():
    data = load(REGISTRY)
    governance = data["governance"]
    assert governance["automatic_claim_promotion"] is False
    assert governance["mathematical_validity_asserted"] is False
    assert governance["human_authorization_required"] is True
    assert governance["missing_provenance_fails_closed"] is True


def test_schema_is_strict_and_requires_provenance_review_and_evidence():
    schema = load(SCHEMA)
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) >= {
        "claim", "provenance", "required_evidence_classes",
        "evidence", "independent_review", "governance"
    }
    assert schema["properties"]["certificate_scope"]["const"] == "EVIDENCE_INTEGRITY_AND_SCOPE_ONLY"
    assert schema["properties"]["governance"]["properties"]["automatic_claim_promotion"]["const"] is False
    assert schema["properties"]["governance"]["properties"]["mathematical_validity_asserted"]["const"] is False


def test_rust_verifier_is_registered_and_read_only():
    cargo = CARGO.read_text(encoding="utf-8")
    lib = (ROOT / "rust/independent_review/src/lib.rs").read_text(encoding="utf-8")
    assert 'name = "verify-evidence-certificate"' in cargo
    assert "pub mod certificate;" in lib
    assert RUST_MODULE.exists()
    assert RUST_BIN.exists()
    source = RUST_MODULE.read_text(encoding="utf-8")
    assert "automatic_claim_promotion" in source
    assert "safe_file" in source
    assert "ArtifactMismatch" in source
    assert "Command::new(\"git\")" in source


def test_document_states_limits_and_pending_mathematical_work():
    content = DOC.read_text(encoding="utf-8")
    registry_ids = {case["id"] for case in load(REGISTRY)["cases"]}
    assert registry_ids == {f"D12-C{i:02d}" for i in range(1, 7)}
    assert "does not establish that an argument is mathematically correct" in content
    assert "No P=NP or P≠NP result is claimed." in content
