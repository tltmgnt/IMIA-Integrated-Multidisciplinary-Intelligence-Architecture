from datetime import datetime, timezone
from dataclasses import replace
import pytest
from imia.campaign_evidence_registry import CAMPAIGN_IDS, CampaignEvidenceRegistry, CampaignExecutionRecord, ReproductionArtifact, canonical_digest
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry
from imia.six_campaign_execution_gate import evaluate_cycle

CYCLE = "cycle-test-001"

def make_registry():
    claims = [Claim(f"claim-{i}", f"Claim {i}", "PROPOSED", (f"ev-{i}",)) for i in range(6)]
    registry = CampaignEvidenceRegistry(ProofRegistry(claims=claims))
    for i, problem_id in enumerate(CAMPAIGN_IDS):
        evidence_id = f"ev-{i}"
        registry.register_evidence(EvidenceRecord(
            evidence_id=evidence_id, source_id=f"source-{i}", locator=f"https://example.org/{i}",
            evidence_type="computational-output", collected_at=datetime.now(timezone.utc).isoformat(),
            method="synthetic-test", description="Synthetic fixture; not scientific evidence"))
        output = {"problem_id": problem_id, "observations": [{"value": i}]}
        digest = canonical_digest(output)
        reproduction = ReproductionArtifact(
            f"repro-{i}", f"independent-implementation-{i}", f"independent-operator-{i}",
            f"independent-environment-{i}", "2026-12-22T12:00:00Z", output, digest, "independent-replay")
        registry.register_campaign(CampaignExecutionRecord(
            f"run-{i}", problem_id, f"claim-{i}", "2026-12-22T11:00:00Z",
            "2026-12-22T11:05:00Z", "bounded-synthetic-probe", f"implementation-{i}",
            f"operator-{i}", f"environment-{i}", {"fixture": True, "seed": i},
            output, digest, (evidence_id,), reproduction, metadata={"cycle_id": CYCLE}))
    return registry

def make_reviews(registry):
    formal, adversarial, independent = {}, {}, {}
    for record in registry.campaigns.values():
        formal_payload = {"run_id": record.run_id, "check": "fixture-pass"}
        adversarial_payload = {"run_id": record.run_id, "review": "fixture-red-team"}
        independent_payload = {"run_id": record.run_id, "review": "fixture-independent"}
        formal[record.run_id] = {"status": "PASSED", "artifact_id": f"formal-{record.run_id}", "checker_id": "checker-test", "artifact_payload": formal_payload, "artifact_digest": canonical_digest(formal_payload)}
        adversarial[record.run_id] = {"status": "COMPLETED", "reviewer_id": f"red-team-{record.run_id}", "disposition": "No issue found in declared test scope", "artifact_id": f"red-team-artifact-{record.run_id}", "artifact_payload": adversarial_payload, "artifact_digest": canonical_digest(adversarial_payload)}
        independent[record.run_id] = {"status": "COMPLETED", "reviewer_id": f"reviewer-{record.run_id}", "disposition": "Reproduction inspected", "artifact_id": f"independent-artifact-{record.run_id}", "artifact_payload": independent_payload, "artifact_digest": canonical_digest(independent_payload)}
    return formal, adversarial, independent

def run_gate(registry, formal, adversarial, independent):
    return evaluate_cycle(registry, cycle_id=CYCLE, formal_checks=formal,
                          adversarial_reviews=adversarial, independent_reviews=independent,
                          require_authenticated_reviews=False)

def test_complete_six_campaign_cycle_passes_gate():
    registry = make_registry()
    result = run_gate(registry, *make_reviews(registry))
    assert result["cycle_complete"] and result["status"] == "COMPLETE"
    assert result["campaigns_found"] == 6 and result["cross_campaign_synthesis_ready"]
    assert result["solution_claim"] is False and result["theorem_verified"] is False

def test_missing_campaign_blocks_cycle():
    registry = make_registry()
    registry.campaigns.pop("run-5")
    result = run_gate(registry, *make_reviews(registry))
    assert not result["cycle_complete"]
    assert any("missing campaign dossier" in e for e in result["errors"])

def test_missing_formal_check_blocks_cycle():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal.pop("run-0")
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert any("formal-check outcome is missing" in e for e in result["errors"])

@pytest.mark.parametrize("outcome", ["FAILED", "INCONCLUSIVE"])
def test_nonpassing_formal_outcome_blocks_cycle_and_remains_visible(outcome):
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal["run-0"]["status"] = outcome
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert result["dossiers"][0]["formal_check_status"] == outcome
    assert any("formal-check outcome must be PASSED" in error for error in result["errors"])


def test_tampered_formal_artifact_payload_blocks_cycle():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal["run-0"]["artifact_payload"]["check"] = "tampered"
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert any("formal-check artifact_digest mismatch" in error for error in result["errors"])


def test_missing_review_artifact_blocks_cycle():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    independent["run-0"].pop("artifact_digest")
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert any("independent review artifact_digest is required" in error for error in result["errors"])

def test_not_run_formal_check_blocks_cycle():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal["run-0"]["status"] = "NOT_RUN"
    assert not run_gate(registry, formal, adversarial, independent)["cycle_complete"]

def test_independent_reviewer_must_differ_from_operator():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    independent["run-0"]["reviewer_id"] = "operator-0"
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert any("must differ from campaign operator" in e for e in result["errors"])

def test_other_cycle_dossier_is_not_counted():
    registry = make_registry()
    record = registry.campaigns["run-0"]
    registry.campaigns["run-0"] = replace(record, metadata={"cycle_id": "another-cycle"})
    result = run_gate(registry, *make_reviews(registry))
    assert not result["cycle_complete"]
    assert any(f"missing campaign dossier: {CAMPAIGN_IDS[0]}" in e for e in result["errors"])

def test_synthetic_fixture_never_claims_solution():
    registry = make_registry()
    result = run_gate(registry, *make_reviews(registry))
    assert all(not d["solution_claim"] for d in result["dossiers"])
    assert result["theorem_verified"] is False

def test_invalid_cycle_id_rejected():
    registry = make_registry()
    with pytest.raises(ValueError, match="cycle_id"):
        evaluate_cycle(registry, cycle_id=" ", formal_checks={},
                       adversarial_reviews={}, independent_reviews={})


@pytest.mark.parametrize("payload", [None, [], {}, "review text", 7])
def test_non_object_or_empty_artifact_payload_blocks_cycle(payload):
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal["run-0"]["artifact_payload"] = payload
    formal["run-0"]["artifact_digest"] = canonical_digest(payload)
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert any(
        "formal-check artifact_payload must be a non-empty JSON object" in error
        for error in result["errors"]
    )


def test_malformed_artifact_digest_blocks_cycle():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal["run-0"]["artifact_digest"] = "not-a-sha256"
    result = run_gate(registry, formal, adversarial, independent)
    assert not result["cycle_complete"]
    assert any(
        "formal-check artifact_digest must be a lowercase SHA-256 hex digest" in error
        for error in result["errors"]
    )
