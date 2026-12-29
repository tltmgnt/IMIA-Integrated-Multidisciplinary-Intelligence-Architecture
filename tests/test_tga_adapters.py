import pytest

from imia.tga_adapters import topology_state_to_envelope
from imia.tga_contracts import validate_state_envelope
from imia.tga_omega import TopologyState


def test_recursive_state_adapter_preserves_structure_and_marks_loss():
    state = TopologyState(
        nodes=("b", "a"),
        edges=(("b", "a"),),
        constraints={"temperature": "below_limit"},
        evidence={"thermal_test": "VERIFIED"},
    )
    result = topology_state_to_envelope(
        state, state_id="thermal-system", revision=2, edge_relation="connected_to"
    )
    assert result["lossless"] is False
    assert result["status"] == "ADAPTED_WITH_EXPLICIT_MAPPINGS"
    envelope = result["envelope"]
    assert validate_state_envelope(envelope) == []
    assert envelope["edges"] == [{
        "source": "a", "target": "b", "relation": "connected_to", "directed": False
    }]
    assert envelope["constraints"] == {"temperature": "below_limit"}
    assert envelope["evidence"] == [{"ref": "thermal_test", "status": "unknown"}]
    assert "VERIFIED" in envelope["unknowns"][0]["reason"]


def test_recursive_state_adapter_requires_explicit_relation_mapping():
    state = TopologyState(nodes=("a", "b"), edges=(("a", "b"),))
    with pytest.raises(ValueError, match="edge_relation"):
        topology_state_to_envelope(state, state_id="s", revision=0, edge_relation=" ")


def test_recursive_state_adapter_rejects_non_recursive_state():
    with pytest.raises(TypeError, match="TopologyState"):
        topology_state_to_envelope({}, state_id="s", revision=0, edge_relation="related")


def test_recursive_state_adapter_rejects_boolean_revision():
    state = TopologyState()
    with pytest.raises(ValueError, match="revision"):
        topology_state_to_envelope(state, state_id="s", revision=True, edge_relation="related")
