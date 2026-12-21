from imia.adapters import (
    BiologyAdapter,
    EngineeringAdapter,
    MathematicsAdapter,
    PhysicsAdapter,
    ChemistryAdapter,
    validate_domain,
)
from imia.contracts import Node, ScientificSystem


def system(domain, nodes=None):
    return ScientificSystem("S-1", "Adapter test", domain, nodes=nodes or [])


def test_all_five_adapters_accept_valid_shared_contract():
    for domain in ("mathematics", "physics", "chemistry", "biology", "engineering"):
        result = validate_domain(system(domain))
        assert result.valid
        assert "shared_contract" in result.checks_performed


def test_domain_mismatch_is_error():
    result = PhysicsAdapter().validate(system("chemistry"))
    assert not result.valid
    assert any("domain mismatch" in error for error in result.errors)


def test_physics_warns_when_quantity_has_no_unit():
    result = validate_domain(system("physics", [Node("q1", "Temperature", "quantity")]))
    assert result.valid
    assert any("unit not specified" in warning for warning in result.warnings)


def test_chemistry_warns_when_reaction_balance_not_recorded():
    result = validate_domain(system("chemistry", [Node("r1", "Reaction", "reaction")]))
    assert result.valid
    assert any("reaction balance" in warning for warning in result.warnings)


def test_biology_requires_context_as_warning_not_false_failure():
    result = BiologyAdapter().validate(
        system("biology", [Node("g1", "Gene X", "gene")])
    )
    assert result.valid
    assert any("stable biological identifier" in warning for warning in result.warnings)


def test_engineering_flags_missing_verification_method():
    result = EngineeringAdapter().validate(
        system("engineering", [Node("c1", "Pump", "component")])
    )
    assert result.valid
    assert any("verification_method" in warning for warning in result.warnings)


def test_mathematics_flags_untracked_proof_system():
    result = MathematicsAdapter().validate(
        system("mathematics", [Node("p1", "Proof", "proof", attributes={"statement": "P"})])
    )
    assert result.valid
    assert any("proof_system" in warning for warning in result.warnings)


def test_unknown_domain_is_explicitly_unsupported():
    result = validate_domain(system("unsupported_domain"))
    assert not result.valid
    assert "no domain adapter registered for: unsupported_domain" in result.errors
