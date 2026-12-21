from imia.proof_dependency_auditor import audit_proof_dependencies

def manifest():
    return {"schema": "imia.proof-obligations.v1", "target_claim_id": "RH", "obligations": [
        {"id": "main", "claim_id": "RH", "depends_on": ["lemma-a"], "status": "OPEN", "assumptions": ["classical"]},
        {"id": "lemma-a", "claim_id": "RH-LEMMA-A", "depends_on": ["base"], "status": "VERIFIED", "assumptions": []},
        {"id": "base", "claim_id": "BASE", "depends_on": [], "status": "VERIFIED", "assumptions": ["choice"]},
    ]}

def test_transitive_dependencies_and_assumptions():
    r = audit_proof_dependencies(manifest())
    assert r["reachable_obligations"] == ["base", "lemma-a", "main"]
    assert r["unresolved_obligations"] == ["main"]
    assert r["declared_assumptions"] == ["choice", "classical"]
    assert r["structurally_valid"] is True and r["proof_complete"] is False

def test_missing_dependency():
    m = manifest(); m["obligations"][0]["depends_on"] = ["missing"]
    r = audit_proof_dependencies(m)
    assert any(e["code"] == "MISSING_DEPENDENCY" for e in r["errors"])

def test_cycle_is_deterministic():
    m = manifest(); m["obligations"][2]["depends_on"] = ["main"]
    a, b = audit_proof_dependencies(m), audit_proof_dependencies(m)
    assert a["cycles"] == b["cycles"] == [["base", "main", "lemma-a", "base"]]

def test_duplicate_id():
    m = manifest(); m["obligations"].append(dict(m["obligations"][0]))
    assert any(e["code"] == "DUPLICATE_ID" for e in audit_proof_dependencies(m)["errors"])

def test_unmapped_target():
    m = manifest(); m["target_claim_id"] = "unmapped"
    assert any(e["code"] == "TARGET_CLAIM_UNMAPPED" for e in audit_proof_dependencies(m)["errors"])

def test_no_promotion_or_registry_mutation():
    r = audit_proof_dependencies(manifest())
    assert r["claim_promoted"] is False and r["proof_registry_mutated"] is False

def test_bad_schema_rejected():
    m = manifest(); m["schema"] = "wrong"
    try: audit_proof_dependencies(m)
    except ValueError as exc: assert "schema" in str(exc)
    else: raise AssertionError("invalid schema should fail")
