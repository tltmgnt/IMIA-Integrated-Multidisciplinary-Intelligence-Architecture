from imia.proof_registry import (
    Assumption, Claim, Dependency, ProofRegistry,
)


def sample_registry():
    return ProofRegistry(
        claims=[
            Claim("c1", "Base lemma", "SUPPORTED"),
            Claim("c2", "Main lemma", "REPRODUCED"),
            Claim("c3", "Theorem", "SUPPORTED"),
            Claim("unrelated", "Independent result", "SUPPORTED"),
        ],
        assumptions=[Assumption("a1", "Regularity assumption")],
        dependencies=[
            Dependency("a1", "c1"),
            Dependency("c1", "c2"),
            Dependency("c2", "c3"),
        ],
    )


def test_valid_registry_and_deterministic_transitive_impact():
    registry = sample_registry()
    assert registry.validate() == []
    assert registry.downstream_impact("a1") == ("c1", "c2", "c3")


def test_cycle_safe_traversal():
    registry = sample_registry()
    registry.dependencies.extend([Dependency("c3", "c1")])
    assert registry.downstream_impact("c1") == ("c2", "c3")


def test_invalidation_report_does_not_mutate():
    registry = sample_registry()
    report = registry.invalidation_report("c1")
    assert report["direct_dependents"] == ["c2"]
    assert report["all_downstream_dependents"] == ["c2", "c3"]
    assert report["claims_to_reopen"] == ["c2", "c3"]
    assert report["mutated"] is False
    assert registry.claims[1].status == "REPRODUCED"


def test_invalidation_reopens_supported_downstream_only():
    updated = sample_registry().invalidate_downstream("c1")
    states = {claim.id: claim.status for claim in updated.claims}
    assert states["c2"] == "UNDER_REVIEW"
    assert states["c3"] == "UNDER_REVIEW"
    assert states["c1"] == "SUPPORTED"
    assert states["unrelated"] == "SUPPORTED"


def test_unknown_artifact_rejected():
    try:
        sample_registry().downstream_impact("missing")
    except KeyError as error:
        assert "unknown artifact" in str(error)
    else:
        raise AssertionError("unknown artifact must be rejected")


def test_duplicate_and_dangling_dependencies_reported():
    registry = sample_registry()
    registry.dependencies.extend([
        Dependency("c1", "c2"),
        Dependency("missing", "c3"),
    ])
    errors = registry.validate()
    assert any("duplicate dependency" in error for error in errors)
    assert any("unknown prerequisite" in error for error in errors)


def test_round_trip_preserves_registry():
    registry = sample_registry()
    restored = ProofRegistry.from_dict(registry.to_dict())
    assert restored.to_dict() == registry.to_dict()
