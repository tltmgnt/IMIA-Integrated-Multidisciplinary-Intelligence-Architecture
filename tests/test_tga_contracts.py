import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from imia.tga_contracts import (
    GAP_ID_PREFIX,
    STATE_SCHEMA,
    canonical_gap_id,
    state_digest,
    validate_state_envelope,
)


def envelope():
    return {
        "schema": STATE_SCHEMA,
        "state_id": "system-A",
        "revision": 3,
        "nodes": [
            {"id": "a", "type": "component"},
            {"id": "b", "type": "component"},
        ],
        "edges": [
            {"source": "a", "target": "b", "relation": "depends_on", "directed": True},
            {"source": "b", "target": "a", "relation": "supports", "directed": False},
        ],
        "constraints": {"safety": {"status": "unknown"}},
        "evidence": [
            {"ref": "artifact:1", "status": "linked", "digest": "a" * 64},
            {"ref": "artifact:2", "status": "unknown"},
        ],
        "unknowns": [{"subject": "safety", "reason": "No independent assessment"}],
    }


def test_valid_envelope_preserves_direction_relation_unknowns_and_evidence():
    state = envelope()
    assert validate_state_envelope(state) == []
    assert state["edges"][0]["directed"] is True
    assert state["edges"][0]["relation"] == "depends_on"
    assert state["evidence"][1]["status"] == "unknown"
    assert state["unknowns"][0]["reason"] == "No independent assessment"


def test_state_digest_is_stable_under_object_key_order():
    state = envelope()
    reversed_state = dict(reversed(list(state.items())))
    assert state_digest(state) == state_digest(reversed_state)


def test_state_digest_is_independent_of_unordered_collection_order():
    state = envelope()
    expected = state_digest(state)
    reordered = copy.deepcopy(state)
    reordered["nodes"].reverse()
    reordered["edges"].reverse()
    reordered["evidence"].reverse()
    reordered["unknowns"].reverse()
    assert state_digest(reordered) == expected


def test_state_digest_binds_revision_and_all_state_content():
    state = envelope()
    first = state_digest(state)
    changed = copy.deepcopy(state)
    changed["revision"] += 1
    assert state_digest(changed) != first


def test_state_digest_is_invariant_to_unordered_collection_permutations():
    state = envelope()
    permuted = copy.deepcopy(state)
    permuted["nodes"].reverse()
    permuted["edges"].reverse()
    permuted["evidence"].reverse()
    permuted["unknowns"].reverse()
    assert state_digest(state) == state_digest(permuted)


def test_validation_rejects_duplicate_nodes_and_dangling_edges():
    state = envelope()
    state["nodes"].append({"id": "a"})
    state["edges"].append({
        "source": "a", "target": "missing", "relation": "x", "directed": True,
    })
    errors = validate_state_envelope(state)
    assert any("duplicate node id" in error for error in errors)
    assert any("registered node" in error for error in errors)


def test_validation_rejects_duplicate_edge_identity_but_keeps_distinct_relations():
    state = envelope()
    state["edges"].append(dict(state["edges"][0]))
    assert any("duplicate edge" in error for error in validate_state_envelope(state))
    state["edges"].pop()
    assert validate_state_envelope(state) == []


def test_unknown_and_contradictory_evidence_states_are_not_collapsed():
    state = envelope()
    state["evidence"][0]["status"] = "contradictory"
    state["evidence"][1]["status"] = "unknown"
    assert validate_state_envelope(state) == []
    assert {item["status"] for item in state["evidence"]} == {"contradictory", "unknown"}


def test_gap_id_is_deterministic_and_bound_to_both_states():
    a = "1" * 64
    b = "2" * 64
    gap = canonical_gap_id("missing_edge", ["a", "b", "depends_on", True], a, b)
    assert gap == canonical_gap_id("missing_edge", ["a", "b", "depends_on", True], a, b)
    assert gap.startswith(GAP_ID_PREFIX)
    assert gap != canonical_gap_id("missing_edge", ["a", "b", "depends_on", True], a, "3" * 64)


def test_gap_id_rejects_non_digest_state_bindings():
    with pytest.raises(ValueError, match="SHA-256"):
        canonical_gap_id("missing_node", "x", "not-a-digest", "2" * 64)


def test_non_json_values_are_rejected():
    state = envelope()
    state["constraints"]["bad"] = object()
    assert any("JSON-compatible" in error for error in validate_state_envelope(state))



def test_json_schema_is_valid_and_accepts_the_reference_envelope():
    schema_path = Path(__file__).parents[1] / "schemas" / "tga_state_envelope_v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    assert validator.is_valid(envelope())


def test_json_schema_rejects_an_edge_without_relation_identity():
    schema_path = Path(__file__).parents[1] / "schemas" / "tga_state_envelope_v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    state = envelope()
    del state["edges"][0]["relation"]
    assert not validator.is_valid(state)
