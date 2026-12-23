from dataclasses import replace

import pytest

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.cross_domain_evidence import assess_mapping_evidence
from imia.cross_domain_evidence_reproduction import expected_review_set_digest
from imia.cross_domain_evidence_review import assess_evidence_relevance
from imia.evidence import EvidenceRecord
from imia.review_attestation import (
    ReviewAttestationRegistry,
    assess_attested_evidence_relevance,
    assess_attested_review_reproduction,
)

KEY = b"review-attestation-test-key-with-at-least-32-bytes"


def make_inputs():
    evidence_registry = CampaignEvidenceRegistry()
    for evidence_id in ("ev-a", "ev-b"):
        evidence_registry.register_evidence(EvidenceRecord(
            evidence_id=evidence_id, source_id="synthetic:source",
            locator=f"fixture://{evidence_id}", evidence_type="synthetic_test_fixture",
            collected_at="2026-12-22T12:00:00+00:00", method="synthetic_fixture",
            description="Synthetic fixture only.", metadata={"synthetic": True},
        ))
    mapping = {
        "mapping_id": "map-attest-001", "source_domain": "algebra",
        "target_domain": "topology", "source_pattern_id": "p1", "target_pattern_id": "p2",
        "relation": "ANALOGY", "rationale": "Synthetic test mapping.",
        "assumptions": ["fixed definitions"],
        "preservation_obligations": ["identify invariant"],
        "evidence_refs": ["ev-a", "ev-b"], "proposer_id": "synthetic:author",
    }
    mapping_assessment = assess_mapping_evidence(mapping, evidence_registry)
    resolved = {
        item["evidence_id"]: item for item in mapping_assessment["resolved_evidence"]
    }
    reviews = []
    for evidence_id in ("ev-a", "ev-b"):
        reviews.append({
            "mapping_id": mapping_assessment["mapping"]["mapping_id"],
            "mapping_digest": mapping_assessment["mapping"]["mapping_digest"],
            "evidence_snapshot_digest": mapping_assessment["evidence_snapshot_digest"],
            "evidence_id": evidence_id,
            "evidence_digest": resolved[evidence_id]["record_digest"],
            "verdict": "RELEVANT",
            "reviewer_id": f"synthetic:reviewer-{evidence_id}",
            "reviewed_at": "2026-12-22T13:00:00+00:00",
            "rationale": "Synthetic reviewer rationale only.",
        })
    return mapping_assessment, reviews


def make_registry(*, execution_valid=True, authorized=True):
    return ReviewAttestationRegistry(
        signing_key=KEY,
        authorize_identity=lambda actor, role, digest: (
            authorized and actor.startswith("synthetic:") and len(digest) == 64
        ),
        verify_execution_attestation=lambda token, digest, operator, implementation, environment: (
            execution_valid and token == "signed-run-token"
            and len(digest) == 64 and all((operator, implementation, environment))
        ),
        clock=lambda: 100.0,
    )


def attested_reviews():
    registry = make_registry()
    mapping_assessment, reviews = make_inputs()
    author_id = mapping_assessment["mapping"]["proposer_id"]
    primary_operator = "synthetic:primary-operator"
    attestation_ids = {}
    for review in reviews:
        record = registry.attest_review(
            review, author_id=author_id, primary_operator_id=primary_operator,
        )
        attestation_ids[review["evidence_id"]] = record["attestation_id"]
    result = assess_attested_evidence_relevance(
        mapping_assessment, reviews, attestation_ids, registry,
        primary_operator_id=primary_operator,
    )
    return registry, result, reviews, primary_operator


def reproduction_record(assessment):
    digest = expected_review_set_digest(assessment)
    return {
        "reproduction_id": "synthetic-reproduction-001",
        "mapping_id": assessment["mapping_id"],
        "mapping_digest": assessment["mapping_digest"],
        "evidence_snapshot_digest": assessment["evidence_snapshot_digest"],
        "review_set_digest": digest,
        "replayed_review_set_digest": digest,
        "output_digest": digest,
        "operator_id": "synthetic:independent-operator",
        "implementation_id": "synthetic:independent-implementation",
        "environment_id": "synthetic:isolated-environment",
        "executed_at": "2026-12-22T14:00:00+00:00",
        "method": "independent canonical replay",
        "method_difference": "separately implemented replay procedure",
        "execution_attestation": "DECLARED_EXECUTED",
        "execution_attestation_token": "signed-run-token",
    }


def test_m66_review_requires_authenticated_independent_reviewer_records():
    registry, result, _, _ = attested_reviews()
    assert result["status"] == "UNDER_REVIEW"
    assert result["reviewer_identity_authenticated"] is True
    assert result["independent_review_attestations_verified"] is True
    assert len(result["review_attestations"]) == 2
    assert result["evidence_support_established"] is False
    assert result["equivalence_established"] is False
    assert result["theorem_verified"] is False
    assert registry.audit_is_valid()


def test_missing_review_attestation_blocks_m66_completion():
    registry = make_registry()
    mapping, reviews = make_inputs()
    result = assess_attested_evidence_relevance(
        mapping, reviews, {}, registry,
        primary_operator_id="synthetic:primary-operator",
    )
    assert result["status"] == "BLOCKED"
    assert result["reviewer_identity_authenticated"] is False
    assert result["evidence_support_established"] is False


def test_reviewer_must_differ_from_mapping_author_and_primary_operator():
    registry = make_registry()
    mapping, reviews = make_inputs()
    with pytest.raises(PermissionError, match="author and primary operator"):
        registry.attest_review(
            reviews[0], author_id=reviews[0]["reviewer_id"],
            primary_operator_id="synthetic:primary-operator",
        )
    with pytest.raises(PermissionError, match="author and primary operator"):
        registry.attest_review(
            reviews[0], author_id=mapping["mapping"]["proposer_id"],
            primary_operator_id=reviews[0]["reviewer_id"],
        )


def test_review_attestation_binds_exact_review_content():
    registry = make_registry()
    mapping, reviews = make_inputs()
    review = reviews[0]
    record = registry.attest_review(
        review, author_id=mapping["mapping"]["proposer_id"],
        primary_operator_id="synthetic:primary-operator",
    )
    changed = dict(review, rationale="Changed after attestation")
    result = registry.verify_review(
        changed, record["attestation_id"],
        author_id=mapping["mapping"]["proposer_id"],
        primary_operator_id="synthetic:primary-operator",
    )
    assert result["verified"] is False
    assert result["decision"] == "REVIEW_ATTESTATION_INVALID"


def test_unauthorized_reviewer_cannot_attest():
    registry = make_registry(authorized=False)
    mapping, reviews = make_inputs()
    with pytest.raises(PermissionError, match="not authorized"):
        registry.attest_review(
            reviews[0], author_id=mapping["mapping"]["proposer_id"],
            primary_operator_id="synthetic:primary-operator",
        )


def test_m67_reproduction_requires_authenticated_m66_review_set():
    registry = make_registry()
    mapping, reviews = make_inputs()
    plain_review_assessment = assess_evidence_relevance(mapping, reviews)
    reproduction = reproduction_record(plain_review_assessment)
    with pytest.raises(PermissionError, match="valid signed independent reviewer"):
        registry.attest_reproduction(
            plain_review_assessment, reproduction,
            primary_operator_id="synthetic:primary-operator",
            primary_implementation_id="synthetic:primary-implementation",
            primary_environment_id="synthetic:primary-environment",
        )


def test_attested_m67_reproduction_requires_external_execution_verifier():
    registry, review_assessment, _, primary_operator = attested_reviews()
    reproduction = reproduction_record(review_assessment)
    record = registry.attest_reproduction(
        review_assessment, reproduction,
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    result = assess_attested_review_reproduction(
        review_assessment, reproduction, record["attestation_id"], registry,
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    assert result["status"] == "INDEPENDENTLY_ATTESTED_REVIEW_REPLAY"
    assert result["independent_execution_verified"] is True
    assert result["evidence_support_established"] is False
    assert result["equivalence_established"] is False
    assert result["theorem_verified"] is False


def test_declared_reproduction_without_trusted_external_token_is_rejected():
    registry, review_assessment, _, primary_operator = attested_reviews()
    reproduction = reproduction_record(review_assessment)
    reproduction["execution_attestation_token"] = "unverified"
    with pytest.raises(PermissionError, match="not verified"):
        registry.attest_reproduction(
            review_assessment, reproduction,
            primary_operator_id=primary_operator,
            primary_implementation_id="synthetic:primary-implementation",
            primary_environment_id="synthetic:primary-environment",
        )


def test_reproduction_requires_distinct_operator_implementation_and_environment():
    registry, review_assessment, _, primary_operator = attested_reviews()
    for field, value, message in (
        ("operator_id", primary_operator, "operator must differ"),
        ("implementation_id", "synthetic:primary-implementation", "implementation must differ"),
        ("environment_id", "synthetic:primary-environment", "environment must differ"),
    ):
        reproduction = reproduction_record(review_assessment)
        reproduction[field] = value
        with pytest.raises(PermissionError, match=message):
            registry.attest_reproduction(
                review_assessment, reproduction,
                primary_operator_id=primary_operator,
                primary_implementation_id="synthetic:primary-implementation",
                primary_environment_id="synthetic:primary-environment",
            )


def test_reproduction_attestation_binds_exact_replay_record():
    registry, review_assessment, _, primary_operator = attested_reviews()
    reproduction = reproduction_record(review_assessment)
    record = registry.attest_reproduction(
        review_assessment, reproduction,
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    changed = dict(reproduction, output_digest="f" * 64)
    result = registry.verify_reproduction(
        review_assessment, changed, record["attestation_id"],
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    assert result["verified"] is False


def test_external_execution_attestation_must_verify_again_at_replay():
    registry, review_assessment, _, primary_operator = attested_reviews()
    reproduction = reproduction_record(review_assessment)
    record = registry.attest_reproduction(
        review_assessment, reproduction,
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    registry._verify_execution_attestation = lambda *args: False
    result = assess_attested_review_reproduction(
        review_assessment, reproduction, record["attestation_id"], registry,
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    assert result["status"] == "BLOCKED"
    assert result["independent_execution_verified"] is False


def test_attestation_tampering_fails_signature_verification():
    registry, review_assessment, _, primary_operator = attested_reviews()
    reproduction = reproduction_record(review_assessment)
    record = registry.attest_reproduction(
        review_assessment, reproduction,
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    registry._records[record["attestation_id"]] = replace(
        registry._records[record["attestation_id"]],
        context={"tampered": True},
    )
    result = registry.verify_reproduction(
        review_assessment, reproduction, record["attestation_id"],
        primary_operator_id=primary_operator,
        primary_implementation_id="synthetic:primary-implementation",
        primary_environment_id="synthetic:primary-environment",
    )
    assert result["verified"] is False
    assert registry.audit_is_valid()



def test_forged_m66_authentication_flags_cannot_replace_signed_review_records():
    registry = make_registry()
    mapping, reviews = make_inputs()
    forged = assess_evidence_relevance(mapping, reviews)
    forged["reviewer_identity_authenticated"] = True
    forged["independent_review_attestations_verified"] = True
    forged["review_attestation_context"] = {
        "author_id": mapping["mapping"]["proposer_id"],
        "primary_operator_id": "synthetic:primary-operator",
    }
    forged["review_attestations"] = [
        {
            "evidence_id": item["evidence_id"],
            "reviewer_id": item["reviewer_id"],
            "attestation_id": "forged",
            "subject_digest": item["review_digest"],
        }
        for item in forged["reviewed_evidence"]
    ]
    with pytest.raises(PermissionError, match="valid signed independent reviewer"):
        registry.attest_reproduction(
            forged, reproduction_record(forged),
            primary_operator_id="synthetic:primary-operator",
            primary_implementation_id="synthetic:primary-implementation",
            primary_environment_id="synthetic:primary-environment",
        )


def test_tampered_review_attestation_metadata_blocks_reproduction():
    registry, review_assessment, _, primary_operator = attested_reviews()
    review_assessment["review_attestations"][0]["subject_digest"] = "0" * 64
    with pytest.raises(PermissionError, match="valid signed independent reviewer"):
        registry.attest_reproduction(
            review_assessment, reproduction_record(review_assessment),
            primary_operator_id=primary_operator,
            primary_implementation_id="synthetic:primary-implementation",
            primary_environment_id="synthetic:primary-environment",
        )



def test_tampered_review_verdict_cannot_be_promoted_into_replay_set():
    registry, review_assessment, _, primary_operator = attested_reviews()
    review_assessment["reviewed_evidence"][0]["verdict"] = "NOT_RELEVANT"
    with pytest.raises(PermissionError, match="valid signed independent reviewer"):
        registry.attest_reproduction(
            review_assessment, reproduction_record(review_assessment),
            primary_operator_id=primary_operator,
            primary_implementation_id="synthetic:primary-implementation",
            primary_environment_id="synthetic:primary-environment",
        )



def test_reproduction_primary_operator_must_match_authenticated_review_context():
    registry, review_assessment, _, _ = attested_reviews()
    reproduction = reproduction_record(review_assessment)
    with pytest.raises(PermissionError, match="authenticated M66 review context"):
        registry.attest_reproduction(
            review_assessment, reproduction,
            primary_operator_id="synthetic:substituted-primary",
            primary_implementation_id="synthetic:primary-implementation",
            primary_environment_id="synthetic:primary-environment",
        )
