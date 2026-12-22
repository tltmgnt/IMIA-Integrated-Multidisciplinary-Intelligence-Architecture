from imia.independent_reproduction import compare_independent_runs, register_independent_reproduction
from imia.proof_registry import Claim, ProofRegistry


def run(env_version="Lean 4.15.0", status="FORMAL_CHECK_PASSED", source="a" * 64, deps=None):
    return {
        "source_sha256": source,
        "dependencies": deps if deps is not None else [{"path": "lake-manifest.json", "sha256": "b" * 64}],
        "toolchain_inventory": {"lean": {"version": env_version}},
        "execution": {"formal_check_status": status, "repository_commit": "deadbeef"},
    }


def test_matching_independent_environments():
    result = compare_independent_runs(run(), run(), primary_environment_id="ci-linux-a",
                                      independent_environment_id="ci-linux-b")
    assert result["status"] == "INDEPENDENT_REPRODUCTION_MATCH"
    assert result["comparisons"]["both_formal_checks_passed"]


def test_same_environment_is_not_independent():
    import pytest
    with pytest.raises(ValueError):
        compare_independent_runs(run(), run(), primary_environment_id="same",
                                 independent_environment_id="same")


def test_source_mismatch_fails():
    result = compare_independent_runs(run(), run(source="c" * 64),
                                      primary_environment_id="a", independent_environment_id="b")
    assert result["status"] == "REPRODUCTION_MISMATCH"


def test_dependency_mismatch_is_distinguished():
    result = compare_independent_runs(run(), run(deps=[{"path": "lake-manifest.json", "sha256": "d" * 64}]),
                                      primary_environment_id="a", independent_environment_id="b")
    assert result["status"] == "DEPENDENCY_ENVIRONMENT_MISMATCH"


def test_toolchain_mismatch_is_distinguished():
    result = compare_independent_runs(run(), run(env_version="Lean 4.16.0"),
                                      primary_environment_id="a", independent_environment_id="b")
    assert result["status"] == "DEPENDENCY_ENVIRONMENT_MISMATCH"


def test_failed_compilation_never_matches():
    result = compare_independent_runs(run(status="FORMAL_CHECK_FAILED"), run(),
                                      primary_environment_id="a", independent_environment_id="b")
    assert result["status"] == "REPRODUCTION_MISMATCH"


def test_registry_persistence_round_trip_without_claim_promotion():
    comparison = compare_independent_runs(run(), run(), primary_environment_id="a",
                                          independent_environment_id="b")
    registry = ProofRegistry(claims=[Claim(id="C1", statement="A proposition")])
    updated = register_independent_reproduction(registry, evidence_id="R1", comparison=comparison)
    restored = ProofRegistry.from_dict(updated.to_dict())
    assert restored.independent_reproductions[0].status == "INDEPENDENT_REPRODUCTION_MATCH"
    assert restored.claims[0].status == "PROPOSED"


def test_registry_rejects_duplicate_environment_identity():
    import pytest
    from imia.proof_registry import IndependentReproductionEvidence
    registry = ProofRegistry(independent_reproductions=[IndependentReproductionEvidence(
        id="R", primary_environment_id="same", independent_environment_id="same",
        status="INDEPENDENT_REPRODUCTION_MATCH", source_sha256="a" * 64,
        comparison_sha256="b" * 64)])
    assert any("distinct environments" in error for error in registry.validate())
