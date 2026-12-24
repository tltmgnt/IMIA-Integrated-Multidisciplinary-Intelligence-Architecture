from copy import deepcopy

from imia.bura_verification import (
    BURAIndependentVerifier,
    VerificationRequest,
    VerificationStatus,
    VerifierAssessment,
    canonical_digest,
)


class DistinctVerifier:
    verifier_id = "verifier-independent-v1"

    def verify(self, request):
        # Independent check in this test fixture: recompute the source digest.
        digest = canonical_digest(request.artifact)
        status = (
            VerificationStatus.REPRODUCED
            if digest == request.artifact_digest
            else VerificationStatus.REJECTED
        )
        return VerifierAssessment(
            verifier_id=self.verifier_id,
            status=status,
            rationale="Detached test verifier recomputed the canonical artifact digest.",
            evidence_refs=("test://verifier/recalculation-001",),
            checked_artifact_digest=digest,
        )


def _request():
    return VerificationRequest.from_artifact(
        result_id="result-001",
        generator_id="research-agent-001",
        artifact={"candidate": {"value": 42}, "scope": "bounded-demo"},
        evidence_refs=("test://source/run-001",),
    )


def test_distinct_verifier_records_reproduction_without_promotion():
    record = BURAIndependentVerifier().verify(_request(), DistinctVerifier())
    assert record.status == "REPRODUCED"
    assert record.verifier_id == "verifier-independent-v1"
    assert record.generator_id != record.verifier_id
    assert record.verification_evidence_refs
    assert record.knowledge_promoted is False
    assert record.scientific_truth_established is False
    assert record.mathematical_proof_established is False


def test_missing_verifier_fails_closed():
    record = BURAIndependentVerifier().verify(_request(), None)
    assert record.status == "BLOCKED"
    assert any("not configured" in error for error in record.errors)


def test_same_generator_and_verifier_identity_fails_closed():
    class SameIdentity(DistinctVerifier):
        verifier_id = "research-agent-001"

    record = BURAIndependentVerifier().verify(_request(), SameIdentity())
    assert record.status == "BLOCKED"
    assert any("differ from generator" in error for error in record.errors)


def test_mutated_source_snapshot_fails_digest_check():
    request = _request()
    changed = deepcopy(request.artifact)
    changed["candidate"]["value"] = 43
    tampered = VerificationRequest(
        result_id=request.result_id,
        generator_id=request.generator_id,
        artifact=changed,
        evidence_refs=request.evidence_refs,
        artifact_digest=request.artifact_digest,
    )
    record = BURAIndependentVerifier().verify(tampered, DistinctVerifier())
    assert record.status == "BLOCKED"
    assert any("digest mismatch" in error for error in record.errors)


def test_missing_source_or_verification_evidence_fails_closed():
    request = VerificationRequest.from_artifact(
        result_id="result-002",
        generator_id="generator-002",
        artifact={"candidate": "x"},
        evidence_refs=(),
    )
    record = BURAIndependentVerifier().verify(request, DistinctVerifier())
    assert record.status == "BLOCKED"
    assert any("source evidence" in error for error in record.errors)

    class NoEvidence(DistinctVerifier):
        def verify(self, request):
            return VerifierAssessment(
                verifier_id=self.verifier_id,
                status=VerificationStatus.REPRODUCED,
                rationale="No evidence supplied.",
                evidence_refs=(),
                checked_artifact_digest=request.artifact_digest,
            )

    valid_request = _request()
    blocked = BURAIndependentVerifier().verify(valid_request, NoEvidence())
    assert blocked.status == "BLOCKED"
    assert any("verification evidence" in error for error in blocked.errors)


def test_verifier_exception_is_blocked_not_accepted():
    class BrokenVerifier(DistinctVerifier):
        def verify(self, request):
            raise RuntimeError("checker unavailable")

    record = BURAIndependentVerifier().verify(_request(), BrokenVerifier())
    assert record.status == "BLOCKED"
    assert any("RuntimeError" in error for error in record.errors)


def test_verifier_must_report_exact_digest_and_matching_identity():
    class MismatchedVerifier(DistinctVerifier):
        def verify(self, request):
            return VerifierAssessment(
                verifier_id="different-identity",
                status=VerificationStatus.REPRODUCED,
                rationale="Claimed reproduction.",
                evidence_refs=("test://verification/001",),
                checked_artifact_digest="0" * 64,
            )

    record = BURAIndependentVerifier().verify(_request(), MismatchedVerifier())
    assert record.status == "BLOCKED"
    assert any("identity does not match" in error for error in record.errors)
    assert any("exact source artifact digest" in error for error in record.errors)
