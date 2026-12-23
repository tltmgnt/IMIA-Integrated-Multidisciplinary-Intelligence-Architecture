from copy import deepcopy
import pytest

from imia.campaign_evidence_registry import CampaignEvidenceRegistry, canonical_digest
from imia.domain_probes import run_six_domain_probe_cycle
from imia.six_domain_evidence_bridge import (
    register_independent_reproduction,
    register_probe_cycle_evidence,
)


def cycle():
    return run_six_domain_probe_cycle("m47-test-cycle")


def register(c):
    registry = CampaignEvidenceRegistry()
    result = register_probe_cycle_evidence(
        c, registry, implementation_id="primary-source-sha",
        operator_id="operator-a", environment_id="python-env-a",
    )
    return registry, result


def test_cycle_registers_six_evidence_records_as_proposed():
    c = cycle()
    registry, result = register(c)
    assert result["campaigns_registered"] == 6
    assert result["campaigns_reproduced"] == 0
    assert result["status"] == "EVIDENCE_REGISTERED_REPRODUCTION_PENDING"
    assert len(registry.evidence) == 6
    assert len(registry.proof_registry.claims) == 6
    assert all(item.status == "PROPOSED" for item in registry.proof_registry.claims)
    assert result["theorem_verified"] is False


def test_cycle_digest_tampering_is_rejected():
    c = cycle()
    c["dossiers"][0]["result"]["tampered"] = True
    with pytest.raises(ValueError, match="cycle digest mismatch"):
        register(c)


def test_missing_configuration_is_rejected():
    c = cycle()
    c["dossiers"][0]["configuration"] = {}
    payload = {key: value for key, value in c.items() if key != "cycle_digest"}
    c["cycle_digest"] = canonical_digest(payload)
    with pytest.raises(ValueError, match="configuration"):
        register(c)


def test_same_implementation_cannot_be_called_independent():
    c = cycle()
    registry, _ = register(c)
    dossier = c["dossiers"][0]
    with pytest.raises(ValueError, match="different implementation"):
        register_independent_reproduction(
            c, registry, problem_id=dossier["campaign_id"],
            reproduction_payload=dossier["result"], reproduction_id="rep-1",
            reproduction_implementation_id=dossier["implementation_id"],
            reproduction_operator_id="operator-b", reproduction_environment_id="env-b",
            reproduced_at="2026-12-22T12:00:00Z",
            primary_implementation_id=dossier["implementation_id"],
            primary_operator_id="operator-a", primary_environment_id="python-env-a",
        )


def test_independent_output_mismatch_is_rejected():
    c = cycle()
    registry, _ = register(c)
    dossier = c["dossiers"][0]
    changed = deepcopy(dossier["result"])
    changed["changed"] = True
    with pytest.raises(ValueError, match="does not match"):
        register_independent_reproduction(
            c, registry, problem_id=dossier["campaign_id"],
            reproduction_payload=changed, reproduction_id="rep-1",
            reproduction_implementation_id="independent-code",
            reproduction_operator_id="operator-b", reproduction_environment_id="env-b",
            reproduced_at="2026-12-22T12:00:00Z",
            primary_implementation_id=dossier["implementation_id"],
            primary_operator_id="operator-a", primary_environment_id="python-env-a",
        )


def test_matching_independent_output_registers_campaign_record():
    c = cycle()
    registry, _ = register(c)
    dossier = c["dossiers"][0]
    result = register_independent_reproduction(
        c, registry, problem_id=dossier["campaign_id"],
        reproduction_payload=deepcopy(dossier["result"]), reproduction_id="rep-1",
        reproduction_implementation_id="independent-code",
        reproduction_operator_id="operator-b", reproduction_environment_id="env-b",
        reproduced_at="2026-12-22T12:00:00Z",
        primary_implementation_id=dossier["implementation_id"],
        primary_operator_id="operator-a", primary_environment_id="python-env-a",
    )
    assert result["status"] == "REPRODUCTION_MATCH_RECORDED"
    assert result["registry_validation"]["valid"] is True
    assert result["claim_status"] == "PROPOSED"
    assert result["theorem_verified"] is False
    assert len(registry.campaigns) == 1


def test_same_operator_and_environment_are_rejected():
    c = cycle()
    registry, _ = register(c)
    dossier = c["dossiers"][0]
    with pytest.raises(ValueError, match="different operator"):
        register_independent_reproduction(
            c, registry, problem_id=dossier["campaign_id"],
            reproduction_payload=dossier["result"], reproduction_id="rep-1",
            reproduction_implementation_id="independent-code",
            reproduction_operator_id="operator-a", reproduction_environment_id="env-b",
            reproduced_at="2026-12-22T12:00:00Z",
            primary_implementation_id=dossier["implementation_id"],
            primary_operator_id="operator-a", primary_environment_id="python-env-a",
        )


def test_evidence_registration_rejects_duplicate_cycle_registration():
    c = cycle()
    registry, _ = register(c)
    with pytest.raises(ValueError, match="already registered"):
        register_probe_cycle_evidence(
            c, registry, implementation_id="primary-source-sha",
            operator_id="operator-a", environment_id="python-env-a",
        )
def test_primary_identity_must_match_recorded_cycle_dossier():
    c = cycle()
    registry, _ = register(c)
    dossier = c["dossiers"][0]
    with pytest.raises(ValueError, match="does not match cycle dossier"):
        register_independent_reproduction(
            c, registry, problem_id=dossier["campaign_id"],
            reproduction_payload=dossier["result"], reproduction_id="rep-1",
            reproduction_implementation_id="independent-code",
            reproduction_operator_id="operator-b", reproduction_environment_id="env-b",
            reproduced_at="2026-12-22T12:00:00Z",
            primary_implementation_id="unrelated-primary-code",
            primary_operator_id="operator-a", primary_environment_id="python-env-a",
        )
def test_primary_operator_must_match_registered_evidence():
    c = cycle()
    registry, _ = register(c)
    dossier = c["dossiers"][0]
    with pytest.raises(ValueError, match="primary operator identity"):
        register_independent_reproduction(
            c, registry, problem_id=dossier["campaign_id"],
            reproduction_payload=dossier["result"], reproduction_id="rep-1",
            reproduction_implementation_id="independent-code",
            reproduction_operator_id="operator-b", reproduction_environment_id="env-b",
            reproduced_at="2026-12-22T12:00:00Z",
            primary_implementation_id=dossier["implementation_id"],
            primary_operator_id="wrong-primary-operator",
            primary_environment_id="python-env-a",
        )
