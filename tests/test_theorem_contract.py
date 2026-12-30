import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from imia.proof_registry import Assumption, Claim, Dependency, ProofRegistry
from imia.theorem_contract import (
    canonical_theorem_json,
    create_theorem_spec,
    register_theorem_spec,
    theorem_digest,
    validate_theorem_spec,
)


def sample_spec(**overrides):
    values = {
        "theorem_id": "thm-nat-add-zero",
        "title": "Natural-number right identity",
        "domain": "number_theory",
        "statement_text": "For every natural number n, n + 0 = n.",
        "variables": [{"id": "var-n", "symbol": "n", "type": "Nat", "quantifier": "FORALL"}],
        "definitions": [{"id": "def-add", "name": "addition", "statement": "Natural-number addition."}],
        "assumptions": [{"id": "assumption-nat", "statement": "n is a natural number."}],
        "proof_obligations": [{
            "id": "obligation-main", "statement": "Show n + 0 = n.",
            "depends_on": ["def-add", "assumption-nat"], "status": "OPEN",
        }],
    }
    values.update(overrides)
    return create_theorem_spec(**values)


def test_create_and_round_trip_contract_is_deterministic():
    spec = sample_spec()
    encoded = canonical_theorem_json(spec)
    assert json.loads(encoded) == spec
    assert theorem_digest(spec) == theorem_digest(json.loads(encoded))
    assert validate_theorem_spec(spec) == []


def test_scope_is_explicit_and_bounded_results_are_not_unrestricted():
    spec = sample_spec(scope_kind="BOUNDED", scope_description="For n <= 100.")
    assert spec["scope"]["kind"] == "BOUNDED"
    assert "For n <= 100" in spec["scope"]["description"]


def test_discharge_requires_evidence_reference():
    with pytest.raises(ValueError, match="evidence_refs"):
        sample_spec(proof_obligations=[{
            "id": "obligation-main", "statement": "Show n + 0 = n.", "status": "DISCHARGED",
        }])


def test_unknown_dependency_and_duplicate_ids_are_rejected():
    spec = sample_spec()
    spec["proof_obligations"][0]["depends_on"] = ["missing"]
    assert any("unknown local dependency" in item for item in validate_theorem_spec(spec))
    spec["assumptions"].append({"id": "def-add", "statement": "collision"})
    assert any("duplicate local artifact id" in item for item in validate_theorem_spec(spec))


def test_local_dependency_cycle_is_rejected():
    spec = sample_spec(proof_obligations=[])
    spec["definitions"] = [
        {"id": "def-a", "name": "A", "statement": "A", "depends_on": ["def-b"]},
        {"id": "def-b", "name": "B", "statement": "B", "depends_on": ["def-a"]},
    ]
    assert "local definition/proof-obligation dependency graph contains a cycle" in validate_theorem_spec(spec)


def test_invalid_json_numbers_are_rejected_by_digest():
    spec = sample_spec()
    spec["metadata"] = {"not_json": float("nan")}
    with pytest.raises(ValueError):
        theorem_digest(spec)


def test_registers_proposed_claim_and_assumptions_without_promotion():
    registry = ProofRegistry(
        claims=[Claim("lemma-1", "Previously reviewed lemma", "SUPPORTED")],
        assumptions=[Assumption("A-existing", "Existing assumption")],
        dependencies=[Dependency("A-existing", "lemma-1", "assumption")],
    )
    spec = sample_spec(
        assumptions=[
            {"id": "A-existing", "statement": "Existing assumption"},
            {"id": "A-new", "statement": "New explicit premise"},
        ],
        dependencies=[{"artifact_id": "lemma-1", "relation": "uses_lemma"}],
        proof_obligations=[{
            "id": "obligation-main", "statement": "Show n + 0 = n.",
            "depends_on": ["def-add", "A-existing", "A-new"], "status": "OPEN",
        }],
    )
    updated = register_theorem_spec(registry, spec)
    theorem = next(item for item in updated.claims if item.id == spec["theorem_id"])
    assert theorem.status == "PROPOSED"
    assert "theorem-spec-sha256:" + theorem_digest(spec) in theorem.provenance
    assert {item.id for item in updated.assumptions} == {"A-existing", "A-new"}
    assert ("lemma-1", spec["theorem_id"], "uses_lemma") in {
        (edge.prerequisite_id, edge.dependent_id, edge.relation) for edge in updated.dependencies
    }
    assert registry.claims == [Claim("lemma-1", "Previously reviewed lemma", "SUPPORTED")]
    assert updated.validate() == []


def test_registration_rejects_unregistered_external_dependency():
    spec = sample_spec(dependencies=[{"artifact_id": "unknown-lemma"}])
    with pytest.raises(ValueError, match="not registered"):
        register_theorem_spec(ProofRegistry(), spec)


def test_external_assumption_conflict_is_rejected():
    registry = ProofRegistry(assumptions=[Assumption("assumption-nat", "Different premise")])
    with pytest.raises(ValueError, match="conflicts"):
        register_theorem_spec(registry, sample_spec())


def test_existing_inactive_assumption_cannot_be_reused():
    registry = ProofRegistry(assumptions=[
        Assumption("assumption-nat", "n is a natural number.", "CHALLENGED")
    ])
    with pytest.raises(ValueError, match="not active"):
        register_theorem_spec(registry, sample_spec())


def test_json_schema_accepts_theorem_contract():
    schema_path = Path(__file__).parents[1] / "schemas" / "general_theorem.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(sample_spec()))
    assert errors == []



@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("statement", "formalization_status"), []),
        (("scope", "kind"), {}),
        (("variables", 0, "quantifier"), []),
        (("proof_obligations", 0, "status"), {}),
    ],
)
def test_unhashable_enum_values_fail_closed_without_raising(path, value):
    spec = sample_spec()
    target = spec
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    errors = validate_theorem_spec(spec)
    assert errors
    assert any("invalid" in error or "required" in error for error in errors)


def test_required_fields_and_unknown_fields_fail_closed():
    spec = sample_spec()
    del spec["proof_obligations"]
    spec["surprise"] = True
    errors = validate_theorem_spec(spec)
    assert any("missing required fields" in item for item in errors)
    assert any("unknown fields" in item for item in errors)


def test_statement_formalization_state_is_required():
    spec = sample_spec()
    del spec["statement"]["formalization_status"]
    assert any("formalization_status is required" in item for item in validate_theorem_spec(spec))


def test_conclusion_must_preserve_exact_submitted_statement():
    spec = sample_spec()
    spec["conclusion"]["text"] = "A different proposition."
    assert any("must exactly preserve" in item for item in validate_theorem_spec(spec))


def test_registration_rejects_self_dependency():
    spec = sample_spec(dependencies=[{"artifact_id": "thm-nat-add-zero"}])
    with pytest.raises(ValueError, match="cannot depend on itself"):
        register_theorem_spec(ProofRegistry(), spec)


def test_text_only_proof_obligation_matches_python_and_json_schema():
    spec = sample_spec(proof_obligations=[{
        "id": "obligation-main", "text": "Show n + 0 = n.", "status": "OPEN"
    }])
    assert validate_theorem_spec(spec) == []
    schema_path = Path(__file__).parents[1] / "schemas" / "general_theorem.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert list(Draft202012Validator(schema).iter_errors(spec)) == []


def test_empty_artifact_text_and_malformed_source_refs_are_rejected():
    spec = sample_spec()
    spec["assumptions"][0]["source_refs"] = "not-an-array"
    assert any("source_refs must be an array" in item for item in validate_theorem_spec(spec))
    spec = sample_spec()
    spec["definitions"][0]["statement"] = ""
    assert any("statement must be a non-empty string" in item for item in validate_theorem_spec(spec))
