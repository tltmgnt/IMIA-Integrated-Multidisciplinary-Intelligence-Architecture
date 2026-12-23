from datetime import datetime, timezone
import pytest
from imia.campaign_evidence_registry import (
    CAMPAIGN_IDS, CampaignEvidenceRegistry, CampaignExecutionRecord,
    ReproductionArtifact, canonical_digest,
)
from imia.cross_campaign_synthesis import CrossCampaignEvidenceSynthesizer
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry

def fixture_registry():
    proof = ProofRegistry(claims=[
        Claim(f"claim-{i}", f"Claim {i}", "SUPPORTED", (f"ev-{i}",))
        for i in range(6)
    ])
    registry = CampaignEvidenceRegistry(proof)
    for i in range(6):
        registry.register_evidence(EvidenceRecord(
            evidence_id=f"ev-{i}", source_id=f"source-{i}",
            locator=f"https://example.org/{i}", evidence_type="synthetic-fixture",
            collected_at=datetime.now(timezone.utc).isoformat(),
            method="test-fixture", description="Synthetic only; not a research finding"))
    return registry

def add_campaign(registry, i, observations, problem=None, run_id=None):
    problem = problem or CAMPAIGN_IDS[i]
    run_id = run_id or f"run-{i}"
    output = {"observations": observations, "fixture": True}
    digest = canonical_digest(output)
    reproduction = ReproductionArtifact(
        f"repro-{run_id}", f"independent-impl-{run_id}", f"independent-operator-{run_id}",
        f"independent-env-{run_id}", "2026-12-22T12:00:00Z", output, digest,
        "independent-fixture-replay")
    record = CampaignExecutionRecord(
        run_id, problem, f"claim-{i}", "2026-12-22T11:00:00Z",
        "2026-12-22T11:05:00Z", "synthetic-fixture", f"impl-{i}",
        f"operator-{i}", f"env-{i}", {"fixture": True}, output, digest,
        (f"ev-{i}",), reproduction)
    registry.register_campaign(record)

def obs(i, value=1, pattern="shared-operator", unit="dimensionless", scope="test-scope"):
    return {"pattern_id": pattern, "description": "Synthetic observation",
            "value": value, "unit": unit, "scope": scope, "evidence_id": f"ev-{i}"}

def test_six_campaign_shared_pattern_is_proposed_not_discovered():
    registry = fixture_registry()
    for i in range(6):
        add_campaign(registry, i, [obs(i)])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert len(result.eligible_campaigns) == 6
    assert len(result.shared_patterns) == 1
    assert result.shared_patterns[0]["campaign_count"] == 6
    assert result.hypotheses[0]["status"] == "PROPOSED"
    assert result.hypotheses[0]["theorem_verified"] is False

def test_different_values_are_flagged_for_review_not_declared_contradiction():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0, 1)])
    add_campaign(registry, 1, [obs(1, 2)])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert len(result.evidence_conflicts) == 1
    assert result.evidence_conflicts[0]["classification"] == "VALUE_DISAGREEMENT_REQUIRES_REVIEW"
    assert "not automatically a contradiction" in result.evidence_conflicts[0]["interpretation"]

def test_distinct_scopes_are_not_compared():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0, scope="finite")])
    add_campaign(registry, 1, [obs(1, scope="continuous")])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert not result.shared_patterns and not result.evidence_conflicts

def test_distinct_units_are_not_compared():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0, unit="meters")])
    add_campaign(registry, 1, [obs(1, unit="seconds")])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert not result.shared_patterns

def test_same_campaign_multiple_runs_do_not_meet_cross_campaign_threshold():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)], run_id="run-0-first")
    add_campaign(registry, 0, [obs(0)], run_id="run-0-second")
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert len(result.eligible_campaigns) == 2
    assert not result.shared_patterns
    assert not result.evidence_conflicts

def test_unlinked_observation_evidence_excludes_campaign():
    registry = fixture_registry()
    add_campaign(registry, 0, [{"pattern_id":"x","description":"x","value":1,
        "unit":"u","scope":"s","evidence_id":"not-linked"}])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert not result.eligible_campaigns
    assert "not linked" in result.excluded_campaigns[0][1]

def test_malformed_observation_excludes_campaign():
    registry = fixture_registry()
    add_campaign(registry, 0, [{"pattern_id":"x"}])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert not result.eligible_campaigns
    assert "missing observation fields" in result.excluded_campaigns[0][1]

def test_invalid_campaign_assurance_excludes_campaign():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)])
    record = registry.campaigns["run-0"]
    registry.campaigns["run-0"] = CampaignExecutionRecord(
        **{**record.__dict__, "output_digest":"bad"})
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert not result.eligible_campaigns
    assert "campaign assurance failed" in result.excluded_campaigns[0][1]

def test_min_campaigns_must_be_at_least_two():
    with pytest.raises(ValueError):
        CrossCampaignEvidenceSynthesizer(fixture_registry()).synthesize(min_campaigns=1)

def test_min_campaigns_threshold_is_respected():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)])
    add_campaign(registry, 1, [obs(1)])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize(min_campaigns=3)
    assert not result.shared_patterns

def test_hypothesis_ids_are_deterministic():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)])
    add_campaign(registry, 1, [obs(1)])
    first = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    second = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert first.hypotheses[0]["hypothesis_id"] == second.hypotheses[0]["hypothesis_id"]

def test_registry_claim_states_are_not_mutated():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)])
    add_campaign(registry, 1, [obs(1)])
    before = [c.status for c in registry.proof_registry.claims]
    CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert [c.status for c in registry.proof_registry.claims] == before

def test_tampered_non_json_observation_value_fails_closed():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)])
    # Simulate post-registration mutation of nested output data. The registry
    # validator must reject the altered record before synthesis can use it.
    registry.campaigns["run-0"].output["observations"][0]["value"] = {"bad": object()}
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert not result.eligible_campaigns
    assert "campaign assurance failed" in result.excluded_campaigns[0][1]
    assert "not canonical JSON data" in result.excluded_campaigns[0][1]

def test_empty_observations_are_valid_but_do_not_synthesize():
    registry = fixture_registry()
    add_campaign(registry, 0, [])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert result.eligible_campaigns == ("run-0",)
    assert not result.hypotheses

def test_synthesis_does_not_claim_causality_or_proof():
    registry = fixture_registry()
    add_campaign(registry, 0, [obs(0)])
    add_campaign(registry, 1, [obs(1)])
    result = CrossCampaignEvidenceSynthesizer(registry).synthesize()
    assert any("does not infer theorem truth" in item for item in result.limitations)
