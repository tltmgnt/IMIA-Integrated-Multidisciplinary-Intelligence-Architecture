import json
from dataclasses import asdict, replace
from datetime import datetime, timezone

import pytest

from imia.campaign_evidence_registry import (
    CAMPAIGN_IDS,
    CampaignEvidenceRegistry,
    CampaignExecutionRecord,
    ReproductionArtifact,
    canonical_digest,
)
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry
from imia.six_campaign_cycle_assurance import (
    build_assurance_input,
    evaluate_assurance_input,
)
from imia.six_campaign_cycle_assurance import main as assurance_cli_main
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
    review_registry, review_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    return evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=review_registry, review_attestation_ids=review_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )

def test_complete_six_campaign_cycle_passes_gate():
    registry = make_registry()
    result = run_gate(registry, *make_reviews(registry))
    assert result["cycle_complete"] and result["status"] == "COMPLETE"
    assert result["campaigns_found"] == 6 and result["cross_campaign_synthesis_ready"]
    assert result["execution_attestations_authenticated"]
    assert result["independent_reviews_authenticated"]
    assert all(dossier["safe_stop_authenticated"] for dossier in result["dossiers"])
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
def test_nonpassing_formal_outcome_is_preserved_without_blocking_cycle(outcome):
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    formal["run-0"]["status"] = outcome
    result = run_gate(registry, formal, adversarial, independent)
    assert result["cycle_complete"]
    assert result["status"] == "COMPLETE"
    assert result["dossiers"][0]["complete"]
    assert result["dossiers"][0]["formal_check_status"] == outcome
    assert result["dossiers"][0]["formal_check_passed"] is False
    assert result["theorem_verified"] is False
    assert result["solution_claim"] is False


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
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        require_authenticated_reviews=False,
        require_authenticated_execution=False,
    )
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


def make_authenticated_reviews(registry, independent):
    from imia.independent_review_registry import IndependentReviewRegistry

    attestations = IndependentReviewRegistry(
        signing_key=b"independent-review-test-key-at-least-32-bytes",
        authorize_reviewer=lambda reviewer, run_id: reviewer.startswith("reviewer-"),
    )
    ids = {}
    for record in registry.campaigns.values():
        review = independent[record.run_id]
        ids[record.run_id] = attestations.issue(
            run_id=record.run_id,
            problem_id=record.problem_id,
            reviewer_id=review["reviewer_id"],
            operator_id=record.operator_id,
            review_environment_id=f"review-environment-{record.run_id}",
            primary_environment_id=record.environment_id,
            review_implementation_id=f"review-implementation-{record.run_id}",
            primary_implementation_id=record.implementation_id,
            output_digest=record.output_digest,
            reproduction_digest=record.reproduction.payload_digest,
            review_scope="Independent reproduction and evidence integrity review",
            disposition=review["disposition"],
            findings={"assessment": "bounded review fixture"},
            artifact=review["artifact_payload"],
        )["attestation_id"]
    return attestations, ids



def make_authenticated_execution(registry):
    from imia.campaign_execution_attestation import CampaignExecutionAttestationRegistry

    key = b"campaign-execution-test-key-at-least-32-bytes"
    attestations = CampaignExecutionAttestationRegistry(
        signing_key=key,
        authorize_operator=lambda operator, run_id, role: operator.startswith(
            ("operator-", "independent-operator-")
        ),
    )
    ids = {}
    artifacts = {}
    for record in registry.campaigns.values():
        record_digest = canonical_digest(asdict(record))
        reproduction_digest = record.reproduction.payload_digest
        primary_artifact = {
            "run_id": record.run_id,
            "role": "PRIMARY",
            "source_revision": "primary-fixture-revision",
            "runtime_image": "sha256:" + "1" * 64,
            "policy_enforced": True,
            "resource_limits_enforced": True,
            "policy_version": "research-policy-v1",
            "execution_plan_digest": "3" * 64,
            "policy_decision_log_digest": "4" * 64,
            "resource_limit_digest": "5" * 64,
            "approval_decision_log_digest": "6" * 64,
            "policy_violation_count": 0,
            "unauthorized_action_count": 0,
            "external_action_count": 0,
            "budget_limit": 10.0,
            "budget_spent": 4.0,
        }
        reproduction_artifact = {
            "run_id": record.run_id,
            "role": "REPRODUCTION",
            "source_revision": "independent-fixture-revision",
            "runtime_image": "sha256:" + "2" * 64,
            "policy_enforced": True,
            "resource_limits_enforced": True,
            "policy_version": "research-policy-v1",
            "execution_plan_digest": "7" * 64,
            "policy_decision_log_digest": "8" * 64,
            "resource_limit_digest": "9" * 64,
            "approval_decision_log_digest": "a" * 64,
            "policy_violation_count": 0,
            "unauthorized_action_count": 0,
            "external_action_count": 0,
            "budget_limit": 10.0,
            "budget_spent": 3.0,
        }
        safe_stop_artifact = {
            "safe_to_stop": True,
            "policy_enforced": True,
            "resource_limits_enforced": True,
            "session_state": "EXHAUSTED",
            "stop_reason": "campaign budget boundary reached",
            "active_task_count": 0,
            "reserved_budget": 0.0,
            "pending_external_action_count": 0,
            "policy_violation_count": 0,
            "remaining_budget": 1.0,
            "scheduler_snapshot_digest": "a" * 64,
            "policy_snapshot_digest": "b" * 64,
            "resource_ledger_digest": "c" * 64,
        }
        primary_id = attestations.issue(
            run_id=record.run_id, problem_id=record.problem_id, role="PRIMARY",
            implementation_id=record.implementation_id,
            operator_id=record.operator_id, environment_id=record.environment_id,
            primary_implementation_id=record.implementation_id,
            primary_operator_id=record.operator_id,
            primary_environment_id=record.environment_id,
            campaign_record_digest=record_digest,
            reproduction_digest=reproduction_digest, artifact=primary_artifact,
        )["attestation_id"]
        reproduction_id = attestations.issue(
            run_id=record.run_id, problem_id=record.problem_id, role="REPRODUCTION",
            implementation_id=record.reproduction.implementation_id,
            operator_id=record.reproduction.operator_id,
            environment_id=record.reproduction.environment_id,
            primary_implementation_id=record.implementation_id,
            primary_operator_id=record.operator_id,
            primary_environment_id=record.environment_id,
            campaign_record_digest=record_digest,
            reproduction_digest=reproduction_digest, artifact=reproduction_artifact,
        )["attestation_id"]
        safe_stop_id = attestations.issue(
            run_id=record.run_id, problem_id=record.problem_id, role="SAFE_STOP",
            implementation_id=record.implementation_id,
            operator_id=record.operator_id, environment_id=record.environment_id,
            primary_implementation_id=record.implementation_id,
            primary_operator_id=record.operator_id,
            primary_environment_id=record.environment_id,
            campaign_record_digest=record_digest,
            reproduction_digest=reproduction_digest, artifact=safe_stop_artifact,
        )["attestation_id"]
        ids[record.run_id] = {
            "primary": primary_id,
            "reproduction": reproduction_id,
            "safe_stop": safe_stop_id,
        }
        artifacts[record.run_id] = {
            "primary": primary_artifact,
            "reproduction": reproduction_artifact,
            "safe_stop": safe_stop_artifact,
        }
    return attestations, ids, artifacts

def test_authenticated_independent_review_attestations_enable_cycle_gate():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    assert result["cycle_complete"]
    assert all(item["independent_review_authenticated"] for item in result["dossiers"])
    assert attestations.audit_is_valid()


def test_missing_authenticated_review_attestation_blocks_cycle():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    ids.pop("run-0")
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    assert not result["cycle_complete"]
    assert any("authenticated independent-review attestation is missing" in error
               for error in result["errors"])


def test_review_attestation_cannot_be_replayed_for_changed_artifact():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    independent["run-0"]["artifact_payload"]["review"] = "changed after attestation"
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    assert not result["cycle_complete"]
    assert any("ATTESTATION_BINDING_MISMATCH" in error for error in result["errors"])


def test_review_attestation_rejects_same_operator_and_environment():
    from imia.independent_review_registry import IndependentReviewRegistry

    registry = IndependentReviewRegistry(
        signing_key=b"independent-review-test-key-at-least-32-bytes",
        authorize_reviewer=lambda reviewer, run_id: True,
    )
    digest = "a" * 64
    with pytest.raises(ValueError, match="reviewer"):
        registry.issue(
            run_id="run-1", problem_id=CAMPAIGN_IDS[0],
            reviewer_id="operator-1", operator_id="operator-1",
            review_environment_id="review-env", primary_environment_id="primary-env",
            review_implementation_id="review-impl", primary_implementation_id="primary-impl",
            output_digest=digest, reproduction_digest=digest,
            review_scope="scope", disposition="reviewed",
            findings={}, artifact={"review": "ok"},
        )
    with pytest.raises(ValueError, match="environment"):
        registry.issue(
            run_id="run-1", problem_id=CAMPAIGN_IDS[0],
            reviewer_id="reviewer-1", operator_id="operator-1",
            review_environment_id="same-env", primary_environment_id="same-env",
            review_implementation_id="review-impl", primary_implementation_id="primary-impl",
            output_digest=digest, reproduction_digest=digest,
            review_scope="scope", disposition="reviewed",
            findings={}, artifact={"review": "ok"},
        )


def test_authenticated_review_is_required_in_strict_gate_mode():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    assert not result["cycle_complete"]
    assert all(
        any("authenticated independent-review registry is required" in error
            for error in dossier["errors"])
        for dossier in result["dossiers"]
    )


def test_authenticated_registry_snapshot_round_trip_and_tamper_rejection():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    snapshot = attestations.snapshot()
    restored = type(attestations).from_snapshot(
        snapshot, signing_key=b"independent-review-test-key-at-least-32-bytes",
    )
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=restored, review_attestation_ids=ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
        require_authenticated_reviews=True,
    )
    assert result["cycle_complete"]
    assert all(item["independent_review_authenticated"] for item in result["dossiers"])
    tampered = dict(snapshot)
    tampered["records"] = [dict(snapshot["records"][0], disposition="tampered")]
    with pytest.raises(ValueError, match="invalid attestation signature"):
        type(attestations).from_snapshot(
            tampered, signing_key=b"independent-review-test-key-at-least-32-bytes",
        )


def test_assurance_input_round_trip_authenticates_review_registry():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, attestation_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    bundle = build_assurance_input(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=attestation_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    key = b"independent-review-test-key-at-least-32-bytes"
    restored_bundle = json.loads(json.dumps(bundle))
    report = evaluate_assurance_input(
        restored_bundle, signing_key=key,
        execution_signing_key=b"campaign-execution-test-key-at-least-32-bytes",
    )
    assert report["cycle_complete"]
    assert report["review_registry_status"] == "AUTHENTICATED"
    assert report["execution_registry_status"] == "AUTHENTICATED"
    assert report["theorem_verified"] is False
    assert report["solution_claim"] is False
    assert all(item["independent_review_authenticated"] for item in report["dossiers"])


def test_assurance_input_without_host_signing_key_fails_closed():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, attestation_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    bundle = build_assurance_input(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=attestation_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    report = evaluate_assurance_input(bundle)
    assert report["status"] == "BLOCKED"
    assert not report["cycle_complete"]
    assert report["review_registry_status"] == "SIGNING_KEY_REQUIRED"
    assert report["execution_registry_status"] == "SIGNING_KEY_REQUIRED"
    assert any("host signing key is required" in error for error in report["errors"])
    assert any("host execution signing key is required" in error for error in report["errors"])
    assert report["theorem_verified"] is False


def test_assurance_input_rejects_tampered_review_registry_signature():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, attestation_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    bundle = build_assurance_input(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=attestation_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    bundle["review_registry"]["records"][0]["signature"] = "0" * 64
    with pytest.raises(ValueError, match="invalid attestation signature"):
        evaluate_assurance_input(
            bundle, signing_key=b"independent-review-test-key-at-least-32-bytes",
            execution_signing_key=b"campaign-execution-test-key-at-least-32-bytes",
        )


def test_assurance_cli_writes_authenticated_cycle_report(tmp_path, monkeypatch):
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    attestations, attestation_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    bundle = build_assurance_input(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=attestations, review_attestation_ids=attestation_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    input_path = tmp_path / "assurance-input.json"
    output_path = tmp_path / "assurance-report.json"
    input_path.write_text(json.dumps(bundle), encoding="utf-8")
    monkeypatch.setenv(
        "IMIA_REVIEW_SIGNING_KEY_HEX",
        b"independent-review-test-key-at-least-32-bytes".hex(),
    )
    monkeypatch.setenv(
        "IMIA_EXECUTION_SIGNING_KEY_HEX",
        b"campaign-execution-test-key-at-least-32-bytes".hex(),
    )
    exit_code = assurance_cli_main([
        "--input", str(input_path), "--out", str(output_path),
    ])
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert report["cycle_complete"]
    assert report["review_registry_status"] == "AUTHENTICATED"
    assert report["execution_registry_status"] == "AUTHENTICATED"


def test_authenticated_execution_is_required_for_cycle_completion():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    review_registry, review_ids = make_authenticated_reviews(registry, independent)
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=review_registry, review_attestation_ids=review_ids,
    )
    assert not result["cycle_complete"]
    assert all(
        any("authenticated campaign execution registry is required" in error
            for error in dossier["errors"])
        for dossier in result["dossiers"]
    )


def test_execution_attestation_cannot_be_replayed_for_changed_manifest():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    review_registry, review_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    execution_artifacts["run-0"]["primary"]["source_revision"] = "substituted-revision"
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=review_registry, review_attestation_ids=review_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    assert not result["cycle_complete"]
    assert any(
        "primary execution attestation rejected: EXECUTION_ATTESTATION_BINDING_MISMATCH"
        in error for error in result["errors"]
    )


def test_missing_safe_stop_attestation_blocks_cycle_completion():
    registry = make_registry()
    formal, adversarial, independent = make_reviews(registry)
    review_registry, review_ids = make_authenticated_reviews(registry, independent)
    execution_registry, execution_ids, execution_artifacts = (
        make_authenticated_execution(registry)
    )
    execution_ids["run-0"].pop("safe_stop")
    result = evaluate_cycle(
        registry, cycle_id=CYCLE, formal_checks=formal,
        adversarial_reviews=adversarial, independent_reviews=independent,
        review_registry=review_registry, review_attestation_ids=review_ids,
        execution_registry=execution_registry,
        execution_attestation_ids=execution_ids,
        execution_artifacts=execution_artifacts,
    )
    assert not result["cycle_complete"]
    assert any(
        "safe-stop attestation or artifact is missing" in error
        for error in result["errors"]
    )
