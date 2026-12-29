from datetime import datetime, timezone
import pytest
from imia.campaign_evidence_registry import (
    CAMPAIGN_IDS, CampaignEvidenceRegistry, CampaignExecutionRecord,
    ReproductionArtifact, canonical_digest,
)
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, Dependency, ProofRegistry

def make_registry():
    proofs = ProofRegistry(
        claims=[Claim("claim-0", "Campaign result", "SUPPORTED", ("ev-0",)),
                Claim("claim-1", "Dependent lemma", "REPRODUCED"),
                Claim("claim-2", "Dependent theorem", "SUPPORTED"),
                Claim("unrelated", "Independent claim", "SUPPORTED")],
        dependencies=[Dependency("claim-0", "claim-1"), Dependency("claim-1", "claim-2")])
    registry = CampaignEvidenceRegistry(proofs)
    registry.register_evidence(EvidenceRecord(
        evidence_id="ev-0", source_id="source-0", locator="https://example.org/data",
        evidence_type="computational-output", collected_at=datetime.now(timezone.utc).isoformat(),
        method="test-fixture", description="Synthetic fixture; not mathematical evidence"))
    return registry

def make_record(problem_id="riemann-hypothesis", run_id="run-0"):
    output = {"result": [1, 2, 3], "status": "bounded_probe"}
    digest = canonical_digest(output)
    reproduction = ReproductionArtifact("repro-0", "independent-impl",
        "independent-reviewer", "independent-env", "2026-12-22T12:00:00Z",
        output, digest, "independent-replay")
    return CampaignExecutionRecord(run_id, problem_id, "claim-0",
        "2026-12-22T11:00:00Z", "2026-12-22T11:05:00Z",
        "bounded-computational-probe", "primary-impl", "primary-operator",
        "primary-env", {"seed": 7, "domain": "finite-test-domain"},
        output, digest, ("ev-0",), reproduction)

def replace_record(record, **changes):
    values = dict(record.__dict__)
    values.update(changes)
    return CampaignExecutionRecord(**values)

def test_all_six_campaigns_validate_and_register():
    for i, problem in enumerate(CAMPAIGN_IDS):
        registry = make_registry()
        result = registry.register_campaign(make_record(problem, f"run-{i}"))
        assert result.valid and result.output_digest_verified
        assert result.reproduction_digest_verified and result.reproduction_output_matches
        assert len(result.resolved_evidence) == 1

def test_unknown_evidence_reference_rejected():
    registry = make_registry()
    with pytest.raises(ValueError, match="unresolved evidence reference"):
        registry.register_campaign(replace_record(make_record(), evidence_ids=("missing",)))

def test_campaign_evidence_must_be_linked_to_claim():
    registry = make_registry()
    with pytest.raises(ValueError, match="not linked to claim"):
        registry.register_campaign(replace_record(make_record(), claim_id="claim-1"))

def test_output_tampering_rejected():
    registry = make_registry()
    with pytest.raises(ValueError, match="output digest mismatch"):
        registry.register_campaign(replace_record(make_record(), output={"tampered": True}))

def test_reproduction_payload_tampering_rejected():
    registry = make_registry()
    record = make_record()
    rep = ReproductionArtifact(**{**record.reproduction.__dict__, "payload": {"tampered": True}})
    with pytest.raises(ValueError, match="reproduction payload digest mismatch"):
        registry.register_campaign(replace_record(record, reproduction=rep))

def test_reproduction_implementation_must_differ():
    registry = make_registry()
    record = make_record()
    rep = ReproductionArtifact(**{**record.reproduction.__dict__,
                                  "implementation_id": record.implementation_id})
    with pytest.raises(ValueError, match="implementation must differ"):
        registry.register_campaign(replace_record(record, reproduction=rep))

def test_reproduction_operator_must_differ():
    registry = make_registry()
    record = make_record()
    rep = ReproductionArtifact(**{**record.reproduction.__dict__, "operator_id": record.operator_id})
    with pytest.raises(ValueError, match="operator must differ"):
        registry.register_campaign(replace_record(record, reproduction=rep))

def test_reproduction_environment_must_differ():
    registry = make_registry()
    record = make_record()
    rep = ReproductionArtifact(**{**record.reproduction.__dict__,
                                  "environment_id": record.environment_id})
    with pytest.raises(ValueError, match="environment must differ"):
        registry.register_campaign(replace_record(record, reproduction=rep))

def test_duplicate_campaign_run_rejected():
    registry = make_registry()
    registry.register_campaign(make_record())
    with pytest.raises(ValueError, match="already registered"):
        registry.register_campaign(make_record())

def test_evidence_change_reopens_transitive_dependents_without_mutation():
    registry = make_registry()
    registry.register_campaign(make_record())
    report = registry.revalidate_changed_evidence("ev-0")
    assert report["root_claims"] == ["claim-0"]
    assert report["affected_claims"] == ["claim-0", "claim-1", "claim-2"]
    assert report["claims_reopened"] == ["claim-0", "claim-1", "claim-2"]
    assert not report["claim_falsity_inferred"] and not report["mutated"]
    current = {c.id: c.status for c in registry.proof_registry.claims}
    proposed = {c.id: c.status for c in report["revised_proof_registry"].claims}
    assert current["claim-0"] == "SUPPORTED"
    assert proposed["claim-0"] == proposed["claim-1"] == proposed["claim-2"] == "UNDER_REVIEW"
    assert proposed["unrelated"] == "SUPPORTED"

def test_unknown_evidence_cannot_trigger_revalidation():
    with pytest.raises(KeyError, match="unknown evidence"):
        make_registry().revalidate_changed_evidence("absent")

def test_round_trip_preserves_campaign_and_evidence():
    registry = make_registry()
    registry.register_campaign(make_record())
    assert CampaignEvidenceRegistry.from_dict(registry.to_dict()).to_dict() == registry.to_dict()

def test_duplicate_evidence_id_rejected():
    registry = make_registry()
    with pytest.raises(ValueError, match="already registered"):
        registry.register_evidence(registry.resolve_evidence("ev-0"))

def test_non_json_output_rejected():
    registry = make_registry()
    with pytest.raises(ValueError, match="not canonical JSON"):
        registry.register_campaign(replace_record(make_record(), output={"bad": object()}))

def test_exactly_six_campaign_ids():
    assert len(CAMPAIGN_IDS) == 6 and len(set(CAMPAIGN_IDS)) == 6


def test_reproduction_input_digest_must_match_campaign_input():
    registry = make_registry()
    record = make_record()
    reproduction = ReproductionArtifact(**{
        **record.reproduction.__dict__, "input_digest": "a" * 64,
    })
    mismatched = replace_record(
        record,
        configuration={"seed": 7, "input_digest": "b" * 64},
        reproduction=reproduction,
    )
    with pytest.raises(ValueError, match="reproduction input digest mismatch"):
        registry.register_campaign(mismatched)
