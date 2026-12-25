from __future__ import annotations

import pytest

from imia.quiver_assurance import build_quiver_assurance_dossier, verify_dossier_fingerprint


def run(commit="abc123"):
    return {"benchmark_id":"B10","implementation":"SageMath rational reference","implementation_version":"10.6","exact_domain":"QQ; dim(V)=2..4; dim(W)=1..2","source_commit":commit,"result_digest":"sha256:result","seeds":[20261225],"fixture_count":48,"checks":{"moment_map":True,"stability":True,"gauge_covariance":True,"gauge_invariance":True},"software_validation":{"status":"passed","commit_sha":commit}}

def reference(name, independent):
    return {"name":name,"version":"1.0","arithmetic":"exact rational","source_digest":f"sha256:{name}","independent_of":independent}

def dossier(**overrides):
    args={"claim_id":"bounded-jordan-quiver","claim_statement":"Declared finite fixtures satisfy recorded checks.","expected_commit":"abc123","scope":{"quiver_type":"Jordan","base_field":"Q","coefficient_domain":"QQ","dimension_vectors":[{"V":2,"W":1},{"V":4,"W":2}],"stability_convention":"Im(I)-generated X,Y-invariant span equals V","moment_map_convention":"[X,Y]+IJ"},"benchmark_runs":[run()],"reference_implementations":[reference("Fraction-oracle",["B2-B8"]),reference("SageMath",["Fraction-oracle"])],"reproducibility":{"seed_manifest_digest":"sha256:seeds","replayed_seed_manifest_digest":"sha256:seeds","fixture_manifest_digest":"sha256:fixtures","replayed_fixture_manifest_digest":"sha256:fixtures","replay_digest":"sha256:replay","replay_matches":True},"independent_review":{"status":"verified","reviewed_commit":"abc123","reviewer":"independent-reviewer","review_report_digest":"sha256:review"}}
    args.update(overrides)
    return build_quiver_assurance_dossier(**args)

def test_complete_dossier_passes_scoped_gates_and_fingerprints():
    result=dossier()
    assert result["claim_state"]=="SUPPORTED_WITHIN_DECLARED_FINITE_SCOPE"
    assert result["gates"]["reference_implementation_inventory"]=="passed"
    assert result["theorem_boundary"]["global_geometry_proved"] is False
    assert verify_dossier_fingerprint(result)

def test_stale_ci_commit_blocks_software_gate():
    item=run(); item["software_validation"]["commit_sha"]="stale"
    result=dossier(benchmark_runs=[item])
    assert result["gates"]["software_validation"]=="blocked"
    assert result["claim_state"]=="BLOCKED"

def test_reproducibility_mismatch_blocks_gate():
    repro={"seed_manifest_digest":"sha256:a","replayed_seed_manifest_digest":"sha256:b","fixture_manifest_digest":"sha256:f","replayed_fixture_manifest_digest":"sha256:f","replay_digest":"sha256:r","replay_matches":True}
    assert dossier(reproducibility=repro)["gates"]["reproducibility"]=="blocked"

def test_failed_gauge_check_is_rejected():
    item=run(); item["checks"]["gauge_invariance"]=False
    with pytest.raises(ValueError,match="gauge_invariance"): dossier(benchmark_runs=[item])

def test_duplicate_benchmarks_are_rejected():
    with pytest.raises(ValueError,match="unique"): dossier(benchmark_runs=[run(),run()])

def test_stale_independent_review_blocks_gate():
    review={"status":"verified","reviewed_commit":"old","reviewer":"reviewer","review_report_digest":"sha256:review"}
    assert dossier(independent_review=review)["gates"]["independent_mathematical_review"]=="blocked"

def test_fingerprint_detects_mutation():
    result=dossier(); result["benchmark_runs"][0]["fixture_count"]=999
    assert not verify_dossier_fingerprint(result)

def test_nonfinite_json_is_rejected():
    item=run(); item["unexpected"]=float("nan")
    with pytest.raises(ValueError,match="JSON-compatible"): dossier(benchmark_runs=[item])

def test_boolean_is_not_valid_fixture_count():
    item=run(); item["fixture_count"]=True
    with pytest.raises(ValueError,match="positive integer"): dossier(benchmark_runs=[item])
