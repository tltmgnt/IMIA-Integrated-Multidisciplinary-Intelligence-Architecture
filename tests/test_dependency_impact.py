import pytest
from imia.dependency_impact import (
    ComponentContract,
    DependencyGraph,
    InterfaceBinding,
    InterfaceContract,
    analyze_interface_compatibility,
    reopen_dependents,
)
from imia.tect_controller import Controller


def test_transitive_cycle_and_isolation():
    g = DependencyGraph(["e", "a", "b", "c", "other"],
                        [("e", "a"), ("a", "b"), ("b", "a"), ("b", "c")])
    assert g.impact(["e"]) == {"changed": ["e"], "affected": ["a", "b", "c"]}
    assert g.affected(["a", "b"]) == ["c"]
    assert g.affected([]) == []


def test_invalid_graph():
    with pytest.raises(ValueError):
        DependencyGraph(["a", "a"], [])
    with pytest.raises(ValueError):
        DependencyGraph(["a"], [("a", "b")])
    with pytest.raises(ValueError):
        DependencyGraph(["a"], []).affected(["b"])


def test_reopen_only_supported_dependents():
    c = Controller()
    for cid in ["c1", "c2", "c3"]:
        c.propose(cid, "claim", "author")
        c.transition(cid, "under_review", "reviewer", "review")
    c.transition("c1", "supported", "reviewer", "support", ["e1"])
    c.transition("c3", "supported", "reviewer", "support", ["e3"])
    g = DependencyGraph(["e", "a", "b", "other"], [("e", "a"), ("a", "b")])
    report = reopen_dependents(g, ["e"], c, {"a": "c1", "b": "c2", "other": "c3"}, "monitor")
    assert report["reopened_claims"] == ["c1"]
    assert c.claim("c1")["status"] == "under_review"
    assert c.claim("c2")["status"] == "under_review"
    assert c.claim("c3")["status"] == "supported"


def test_invalid_mapping_does_not_mutate():
    c = Controller()
    c.propose("c", "claim", "author")
    c.transition("c", "under_review", "reviewer", "review")
    c.transition("c", "supported", "reviewer", "support", ["e"])
    g = DependencyGraph(["e", "a", "b"], [("e", "a"), ("a", "b")])
    with pytest.raises(KeyError):
        reopen_dependents(g, ["e"], c, {"a": "c", "b": "missing"}, "monitor")
    assert c.claim("c")["status"] == "supported"
    with pytest.raises(ValueError):
        reopen_dependents(g, ["e"], c, {"a": "c", "b": "c"}, "monitor")



def test_topological_order_is_deterministic_and_prerequisite_first():
    graph = DependencyGraph(
        ["app", "database", "cache", "config"],
        [("config", "app"), ("database", "app"), ("cache", "app")],
    )
    order = graph.topological_order()
    assert order == ["cache", "config", "database", "app"]


def test_topological_order_rejects_cycles_without_breaking_impact_analysis():
    graph = DependencyGraph(["a", "b", "c"], [("a", "b"), ("b", "a"), ("b", "c")])
    assert graph.affected(["a"]) == ["b", "c"]
    with pytest.raises(ValueError, match="dependency cycle"):
        graph.topological_order()


def test_interface_contracts_accept_exact_provider_consumer_binding():
    components = [
        ComponentContract(
            "storage",
            provides=(InterfaceContract("imia.storage.v1", "1.0"),),
        ),
        ComponentContract(
            "worker",
            requires=(InterfaceContract("imia.storage.v1", "1.0"),),
        ),
        ComponentContract("orchestrator", requires=()),
    ]
    report = analyze_interface_compatibility(
        components,
        [InterfaceBinding("worker", "storage", "imia.storage.v1", "1.0")],
    )
    assert report["status"] == "COMPATIBLE"
    assert report["dependency_order"] == ["orchestrator", "storage", "worker"]
    assert report["assurance"]["semantic_compatibility_established"] is False
    assert report["assurance"]["runtime_behavior_verified"] is False


def test_interface_contracts_fail_closed_on_missing_provider():
    components = [
        ComponentContract(
            "worker",
            requires=(InterfaceContract("imia.queue.v2", "2.0"),),
        )
    ]
    report = analyze_interface_compatibility(components, [])
    assert report["status"] == "INCOMPATIBLE"
    assert "missing provider binding for worker:imia.queue.v2" in report["errors"]


def test_interface_contracts_reject_version_drift():
    components = [
        ComponentContract(
            "provider",
            provides=(InterfaceContract("imia.queue", "2.0"),),
        ),
        ComponentContract(
            "consumer",
            requires=(InterfaceContract("imia.queue", "1.0"),),
        ),
    ]
    report = analyze_interface_compatibility(
        components,
        [InterfaceBinding("consumer", "provider", "imia.queue", "1.0")],
    )
    assert report["status"] == "INCOMPATIBLE"
    assert any("provider version mismatch" in error for error in report["errors"])


def test_interface_contracts_reject_duplicate_bindings_and_unknown_components():
    components = [
        ComponentContract(
            "provider",
            provides=(InterfaceContract("api", "1"),),
        ),
        ComponentContract(
            "consumer",
            requires=(InterfaceContract("api", "1"),),
        ),
    ]
    duplicate = InterfaceBinding("consumer", "provider", "api", "1")
    report = analyze_interface_compatibility(components, [duplicate, duplicate])
    assert report["status"] == "INCOMPATIBLE"
    assert any("duplicate binding" in error for error in report["errors"])
    unknown = analyze_interface_compatibility(
        components, [InterfaceBinding("consumer", "missing", "api", "1")]
    )
    assert unknown["status"] == "INCOMPATIBLE"
    assert any("unknown component" in error for error in unknown["errors"])


def test_interface_dependency_cycles_are_incompatible():
    components = [
        ComponentContract(
            "a",
            provides=(InterfaceContract("a-api", "1"),),
            requires=(InterfaceContract("b-api", "1"),),
        ),
        ComponentContract(
            "b",
            provides=(InterfaceContract("b-api", "1"),),
            requires=(InterfaceContract("a-api", "1"),),
        ),
    ]
    report = analyze_interface_compatibility(
        components,
        [
            InterfaceBinding("a", "b", "b-api", "1"),
            InterfaceBinding("b", "a", "a-api", "1"),
        ],
    )
    assert report["status"] == "INCOMPATIBLE"
    assert any("dependency cycle" in error for error in report["errors"])


def test_interface_contracts_reject_duplicate_component_and_invalid_contract():
    components = [
        ComponentContract("worker"),
        ComponentContract("worker"),
        ComponentContract("provider", provides=(InterfaceContract(" ", "1"),)),
    ]
    report = analyze_interface_compatibility(components, [])
    assert report["status"] == "INCOMPATIBLE"
    assert any("duplicate component" in error for error in report["errors"])
    assert any("interface_id must be nonempty" in error for error in report["errors"])



def test_interface_analyzer_fails_closed_on_malformed_contract_collections():
    components = [ComponentContract("worker", provides=None, requires=None)]
    report = analyze_interface_compatibility(components, [])
    assert report["status"] == "INCOMPATIBLE"
    assert any("provides must be a list or tuple" in error for error in report["errors"])
    assert any("requires must be a list or tuple" in error for error in report["errors"])


def test_interface_analyzer_fails_closed_on_unhashable_binding_endpoints():
    components = [
        ComponentContract("provider", provides=(InterfaceContract("api", "1"),)),
        ComponentContract("consumer", requires=(InterfaceContract("api", "1"),)),
    ]
    report = analyze_interface_compatibility(
        components,
        [InterfaceBinding(["consumer"], "provider", "api", "1")],
    )
    assert report["status"] == "INCOMPATIBLE"
    assert any("binding consumer and provider IDs must be strings" in error
               for error in report["errors"])
