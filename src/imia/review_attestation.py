from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
import time
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from functools import wraps
from threading import RLock
from typing import Any

from imia.cross_domain_correspondence import canonical_digest
from imia.cross_domain_evidence_reproduction import assess_review_reproduction
from imia.cross_domain_evidence_review import (
    assess_evidence_relevance,
    validate_relevance_review,
)

SCHEMA = "imia.review-execution-attestation.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _synchronized(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapped


@dataclass(frozen=True)
class AttestationRecord:
    attestation_id: str
    attestation_type: str
    subject_digest: str
    actor_id: str
    actor_role: str
    issued_at: float
    context: dict[str, Any]
    signature: str

    def signed_payload(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "attestation_id": self.attestation_id,
            "attestation_type": self.attestation_type,
            "subject_digest": self.subject_digest,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "issued_at": self.issued_at,
            "context": self.context,
        }


class ReviewAttestationRegistry:
    """HMAC-signed review and reproduction attestations with host trust callbacks."""

    def __init__(
        self,
        *,
        signing_key: bytes,
        authorize_identity: Callable[[str, str, str], bool],
        verify_execution_attestation: Callable[[str, str, str, str, str], bool],
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(signing_key, bytes) or len(signing_key) < 32:
            raise ValueError("signing_key must contain at least 32 bytes")
        if not callable(authorize_identity):
            raise TypeError("authorize_identity must be callable")
        if not callable(verify_execution_attestation):
            raise TypeError("verify_execution_attestation must be callable")
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._lock = RLock()
        self._signing_key = signing_key
        self._authorize_identity = authorize_identity
        self._verify_execution_attestation = verify_execution_attestation
        self._clock = clock
        self._records: dict[str, AttestationRecord] = {}
        self.events: list[dict[str, Any]] = []

    @_synchronized
    def attest_review(
        self,
        review: dict[str, Any],
        *,
        author_id: str,
        primary_operator_id: str,
    ) -> dict[str, Any]:
        errors = validate_relevance_review(review)
        if errors:
            raise ValueError("invalid M66 review: " + "; ".join(errors))
        reviewer_id = review["reviewer_id"]
        if not isinstance(author_id, str) or not author_id.strip():
            raise ValueError("author_id must be non-empty")
        if not isinstance(primary_operator_id, str) or not primary_operator_id.strip():
            raise ValueError("primary_operator_id must be non-empty")
        if reviewer_id in {author_id, primary_operator_id}:
            raise PermissionError("reviewer must differ from author and primary operator")
        subject_digest = canonical_digest(review)
        context = {
            "author_id": author_id,
            "primary_operator_id": primary_operator_id,
            "mapping_id": review["mapping_id"],
            "mapping_digest": review["mapping_digest"],
            "evidence_snapshot_digest": review["evidence_snapshot_digest"],
            "evidence_id": review["evidence_id"],
            "verdict": review["verdict"],
        }
        self._authorize(author_id, "AUTHOR", subject_digest)
        self._authorize(primary_operator_id, "PRIMARY_OPERATOR", subject_digest)
        self._authorize(reviewer_id, "REVIEWER", subject_digest)
        return self._issue(
            attestation_type="M66_REVIEW",
            subject_digest=subject_digest,
            actor_id=reviewer_id,
            actor_role="REVIEWER",
            context=context,
        )

    @_synchronized
    def verify_review(
        self,
        review: dict[str, Any],
        attestation_id: str,
        *,
        author_id: str,
        primary_operator_id: str,
    ) -> dict[str, Any]:
        record = self._get_verified(attestation_id, "M66_REVIEW", canonical_digest(review))
        if record is None:
            return {"verified": False, "decision": "REVIEW_ATTESTATION_INVALID"}
        expected_context = {
            "author_id": author_id,
            "primary_operator_id": primary_operator_id,
            "mapping_id": review.get("mapping_id"),
            "mapping_digest": review.get("mapping_digest"),
            "evidence_snapshot_digest": review.get("evidence_snapshot_digest"),
            "evidence_id": review.get("evidence_id"),
            "verdict": review.get("verdict"),
        }
        if record.actor_id != review.get("reviewer_id") or record.context != expected_context:
            return {"verified": False, "decision": "REVIEW_ATTESTATION_CONTEXT_MISMATCH"}
        if record.actor_id in {author_id, primary_operator_id}:
            return {"verified": False, "decision": "REVIEWER_NOT_INDEPENDENT"}
        try:
            self._authorize(author_id, "AUTHOR", record.subject_digest)
            self._authorize(primary_operator_id, "PRIMARY_OPERATOR", record.subject_digest)
            self._authorize(record.actor_id, "REVIEWER", record.subject_digest)
        except PermissionError:
            return {"verified": False, "decision": "REVIEW_IDENTITY_AUTHORIZATION_FAILED"}
        return {
            "verified": True, "decision": "REVIEW_ATTESTATION_VERIFIED",
            "attestation_id": attestation_id, "reviewer_id": record.actor_id,
            "subject_digest": record.subject_digest,
        }

    @_synchronized
    def attest_reproduction(
        self,
        review_assessment: dict[str, Any],
        reproduction: dict[str, Any],
        *,
        primary_operator_id: str,
        primary_implementation_id: str,
        primary_environment_id: str,
    ) -> dict[str, Any]:
        if not self._verify_review_assessment_attestations(review_assessment):
            raise PermissionError(
                "M66 reviews require valid signed independent reviewer attestations"
            )
        review_context = review_assessment["review_attestation_context"]
        if primary_operator_id != review_context.get("primary_operator_id"):
            raise PermissionError(
                "primary operator must match the authenticated M66 review context"
            )
        assessment = assess_review_reproduction(review_assessment, reproduction)
        if assessment.get("status") != "REPRODUCED_REVIEW_RECORD":
            raise ValueError("M67 reproduction record is not valid: " +
                             "; ".join(assessment.get("errors", [])))
        for name, value in (
            ("primary_operator_id", primary_operator_id),
            ("primary_implementation_id", primary_implementation_id),
            ("primary_environment_id", primary_environment_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        operator_id = reproduction["operator_id"]
        implementation_id = reproduction["implementation_id"]
        environment_id = reproduction["environment_id"]
        if operator_id == primary_operator_id:
            raise PermissionError("reproduction operator must differ from primary operator")
        if implementation_id == primary_implementation_id:
            raise PermissionError(
                "reproduction implementation must differ from primary implementation"
            )
        if environment_id == primary_environment_id:
            raise PermissionError("reproduction environment must differ from primary environment")
        reviewer_ids = sorted({
            item["reviewer_id"] for item in review_assessment["reviewed_evidence"]
        })
        if operator_id in reviewer_ids:
            raise PermissionError("reproduction operator must differ from all reviewers")
        token = reproduction.get("execution_attestation_token")
        if not isinstance(token, str) or not token.strip():
            raise PermissionError("trusted execution-attestation token is required")
        subject_digest = canonical_digest(reproduction)
        try:
            verified_execution = self._verify_execution_attestation(
                token, subject_digest, operator_id, implementation_id, environment_id,
            )
        except Exception as exc:
            raise PermissionError("execution-attestation verification failed") from exc
        if verified_execution is not True:
            raise PermissionError("trusted execution attestation was not verified")
        self._authorize(primary_operator_id, "PRIMARY_OPERATOR", subject_digest)
        self._authorize(primary_implementation_id, "PRIMARY_IMPLEMENTATION", subject_digest)
        self._authorize(primary_environment_id, "PRIMARY_ENVIRONMENT", subject_digest)
        self._authorize(operator_id, "REPRODUCER", subject_digest)
        context = {
            "primary_operator_id": primary_operator_id,
            "primary_implementation_id": primary_implementation_id,
            "primary_environment_id": primary_environment_id,
            "reviewer_ids": reviewer_ids,
            "mapping_id": reproduction["mapping_id"],
            "mapping_digest": reproduction["mapping_digest"],
            "evidence_snapshot_digest": reproduction["evidence_snapshot_digest"],
            "execution_attestation_verified": True,
        }
        return self._issue(
            attestation_type="M67_REPRODUCTION",
            subject_digest=subject_digest,
            actor_id=operator_id,
            actor_role="REPRODUCER",
            context=context,
        )

    @_synchronized
    def verify_reproduction(
        self,
        review_assessment: dict[str, Any],
        reproduction: dict[str, Any],
        attestation_id: str,
        *,
        primary_operator_id: str,
        primary_implementation_id: str,
        primary_environment_id: str,
    ) -> dict[str, Any]:
        if not self._verify_review_assessment_attestations(review_assessment):
            return {"verified": False, "decision": "REVIEW_ATTESTATIONS_NOT_VERIFIED"}
        base = assess_review_reproduction(review_assessment, reproduction)
        if base.get("status") != "REPRODUCED_REVIEW_RECORD":
            return {"verified": False, "decision": "M67_REPRODUCTION_INVALID"}
        record = self._get_verified(
            attestation_id, "M67_REPRODUCTION", canonical_digest(reproduction),
        )
        if record is None:
            return {"verified": False, "decision": "REPRODUCTION_ATTESTATION_INVALID"}
        review_context = review_assessment["review_attestation_context"]
        if primary_operator_id != review_context.get("primary_operator_id"):
            return {"verified": False, "decision": "PRIMARY_OPERATOR_CONTEXT_MISMATCH"}
        reviewer_ids = sorted({
            item["reviewer_id"] for item in review_assessment["reviewed_evidence"]
        })
        expected_context = {
            "primary_operator_id": primary_operator_id,
            "primary_implementation_id": primary_implementation_id,
            "primary_environment_id": primary_environment_id,
            "reviewer_ids": reviewer_ids,
            "mapping_id": reproduction["mapping_id"],
            "mapping_digest": reproduction["mapping_digest"],
            "evidence_snapshot_digest": reproduction["evidence_snapshot_digest"],
            "execution_attestation_verified": True,
        }
        if (
            record.actor_id != reproduction.get("operator_id")
            or record.actor_role != "REPRODUCER"
            or record.context != expected_context
            or record.actor_id == primary_operator_id
            or reproduction.get("implementation_id") == primary_implementation_id
            or reproduction.get("environment_id") == primary_environment_id
            or record.actor_id in reviewer_ids
        ):
            return {"verified": False, "decision": "REPRODUCTION_ATTESTATION_CONTEXT_MISMATCH"}
        try:
            self._authorize(primary_operator_id, "PRIMARY_OPERATOR", record.subject_digest)
            self._authorize(
                primary_implementation_id, "PRIMARY_IMPLEMENTATION", record.subject_digest
            )
            self._authorize(primary_environment_id, "PRIMARY_ENVIRONMENT", record.subject_digest)
            self._authorize(record.actor_id, "REPRODUCER", record.subject_digest)
        except PermissionError:
            return {"verified": False, "decision": "REPRODUCTION_IDENTITY_AUTHORIZATION_FAILED"}
        token = reproduction.get("execution_attestation_token")
        try:
            verified_execution = self._verify_execution_attestation(
                token, record.subject_digest, record.actor_id,
                reproduction["implementation_id"], reproduction["environment_id"],
            )
        except Exception:  # noqa: BLE001 - external attestation verifier failures must fail closed
            verified_execution = False
        if verified_execution is not True:
            return {"verified": False, "decision": "EXECUTION_ATTESTATION_INVALID"}
        return {
            "verified": True, "decision": "INDEPENDENT_EXECUTION_ATTESTED",
            "attestation_id": attestation_id, "operator_id": record.actor_id,
            "implementation_id": reproduction["implementation_id"],
            "environment_id": reproduction["environment_id"],
            "subject_digest": record.subject_digest,
        }

    def _verify_review_assessment_attestations(
        self, review_assessment: Any,
    ) -> bool:
        if not isinstance(review_assessment, dict):
            return False
        if (
            review_assessment.get("status") != "UNDER_REVIEW"
            or review_assessment.get("independent_review_attestations_verified") is not True
            or review_assessment.get("reviewer_identity_authenticated") is not True
        ):
            return False
        context = review_assessment.get("review_attestation_context")
        reviews = review_assessment.get("reviewed_evidence")
        attestations = review_assessment.get("review_attestations")
        if (
            not isinstance(context, dict)
            or not isinstance(reviews, list)
            or not isinstance(attestations, list)
        ):
            return False
        if len(reviews) == 0 or len(reviews) != len(attestations):
            return False
        author_id = context.get("author_id")
        primary_operator_id = context.get("primary_operator_id")
        if not isinstance(author_id, str) or not isinstance(primary_operator_id, str):
            return False
        review_by_evidence = {
            item.get("evidence_id"): item for item in reviews if isinstance(item, dict)
        }
        seen = set()
        for attestation in attestations:
            if not isinstance(attestation, dict):
                return False
            evidence_id = attestation.get("evidence_id")
            if not isinstance(evidence_id, str) or evidence_id in seen:
                return False
            seen.add(evidence_id)
            review_item = review_by_evidence.get(evidence_id)
            if not isinstance(review_item, dict):
                return False
            attestation_id = attestation.get("attestation_id")
            subject_digest = attestation.get("subject_digest")
            if not isinstance(attestation_id, str) or not isinstance(subject_digest, str):
                return False
            record = self._get_verified(attestation_id, "M66_REVIEW", subject_digest)
            if record is None:
                return False
            expected_context = {
                "author_id": author_id,
                "primary_operator_id": primary_operator_id,
                "mapping_id": review_assessment.get("mapping_id"),
                "mapping_digest": review_assessment.get("mapping_digest"),
                "evidence_snapshot_digest": review_assessment.get("evidence_snapshot_digest"),
                "evidence_id": evidence_id,
                "verdict": review_item.get("verdict"),
            }
            if (
                record.actor_id != attestation.get("reviewer_id")
                or record.actor_id in {author_id, primary_operator_id}
                or record.context != expected_context
                or review_item.get("reviewer_id") != record.actor_id
                or review_item.get("review_digest") != subject_digest
                or attestation.get("reviewer_id") != record.actor_id
            ):
                return False
            try:
                self._authorize(author_id, "AUTHOR", subject_digest)
                self._authorize(primary_operator_id, "PRIMARY_OPERATOR", subject_digest)
                self._authorize(record.actor_id, "REVIEWER", subject_digest)
            except PermissionError:
                return False
        return seen == set(review_by_evidence)

    def _authorize(self, actor_id: str, role: str, subject_digest: str) -> None:
        try:
            allowed = self._authorize_identity(actor_id, role, subject_digest)
        except Exception as exc:
            raise PermissionError(f"{role.lower()} identity authorization failed") from exc
        if allowed is not True:
            raise PermissionError(f"{role.lower()} identity is not authorized")

    def _issue(
        self,
        *,
        attestation_type: str,
        subject_digest: str,
        actor_id: str,
        actor_role: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        issued_at = self._clock()
        if (isinstance(issued_at, bool) or not isinstance(issued_at, (int, float))
                or not math.isfinite(issued_at)):
            raise ValueError("attestation clock must return a finite timestamp")
        attestation_id = secrets.token_urlsafe(24)
        unsigned = {
            "schema": SCHEMA, "attestation_id": attestation_id,
            "attestation_type": attestation_type, "subject_digest": subject_digest,
            "actor_id": actor_id, "actor_role": actor_role,
            "issued_at": float(issued_at), "context": context,
        }
        signature = hmac.new(self._signing_key, _canonical(unsigned), hashlib.sha256).hexdigest()
        record = AttestationRecord(
            attestation_id=attestation_id, attestation_type=attestation_type,
            subject_digest=subject_digest, actor_id=actor_id, actor_role=actor_role,
            issued_at=float(issued_at), context=context, signature=signature,
        )
        self._records[attestation_id] = record
        self._record("ATTESTATION_ISSUED", {
            "attestation_id": attestation_id, "attestation_type": attestation_type,
            "subject_digest": subject_digest, "actor_id": actor_id,
            "actor_role": actor_role, "issued_at": float(issued_at),
        })
        return self.record_snapshot(attestation_id)

    def _get_verified(
        self, attestation_id: str, attestation_type: str, subject_digest: str,
    ) -> AttestationRecord | None:
        if not isinstance(attestation_id, str) or not attestation_id:
            return None
        record = self._records.get(attestation_id)
        if record is None or record.attestation_type != attestation_type:
            return None
        expected = hmac.new(
            self._signing_key, _canonical(record.signed_payload()), hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, record.signature):
            return None
        if not hmac.compare_digest(record.subject_digest, subject_digest):
            return None
        return record

    @_synchronized
    def record_snapshot(self, attestation_id: str) -> dict[str, Any]:
        record = self._records[attestation_id]
        return asdict(record)

    @_synchronized
    def snapshot(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "records": [self.record_snapshot(key) for key in self._records],
            "event_count": len(self.events),
            "audit_valid": self.audit_is_valid(),
        }

    @_synchronized
    def audit_is_valid(self) -> bool:
        previous = "0" * 64
        for index, event in enumerate(self.events):
            payload = {key: value for key, value in event.items() if key != "event_digest"}
            if event.get("sequence") != index or event.get("previous_digest") != previous:
                return False
            if event.get("event_digest") != _digest(payload):
                return False
            previous = event["event_digest"]
        return True

    def _record(self, event_type: str, payload: dict[str, Any]) -> None:
        event = {
            "sequence": len(self.events), "event_type": event_type,
            "payload": json.loads(_canonical(payload)),
            "previous_digest": self.events[-1]["event_digest"] if self.events else "0" * 64,
        }
        event["event_digest"] = _digest(event)
        self.events.append(event)


def assess_attested_evidence_relevance(
    mapping_assessment: dict[str, Any],
    reviews: list[dict[str, Any]],
    attestation_ids: Mapping[str, str],
    registry: ReviewAttestationRegistry,
    *,
    primary_operator_id: str,
) -> dict[str, Any]:
    """Run M66 only when every supplied review has a valid independent attestation."""
    mapping = mapping_assessment.get("mapping", {}) if isinstance(mapping_assessment, dict) else {}
    author_id = mapping.get("proposer_id") if isinstance(mapping, dict) else None
    if not isinstance(author_id, str) or not author_id:
        return _review_blocked(["mapping proposer identity is missing"])
    if not isinstance(attestation_ids, Mapping):
        return _review_blocked(["attestation_ids must map evidence IDs to attestation IDs"])
    verified = []
    for review in reviews if isinstance(reviews, list) else []:
        evidence_id = review.get("evidence_id") if isinstance(review, dict) else None
        attestation_id = attestation_ids.get(evidence_id)
        if not isinstance(attestation_id, str):
            return _review_blocked([f"missing reviewer attestation for evidence {evidence_id}"])
        result = registry.verify_review(
            review, attestation_id, author_id=author_id,
            primary_operator_id=primary_operator_id,
        )
        if result.get("verified") is not True:
            return _review_blocked([
                f"review attestation rejected for {evidence_id}: {result.get('decision')}"
            ])
        verified.append({
            "evidence_id": evidence_id, "reviewer_id": result["reviewer_id"],
            "attestation_id": attestation_id, "subject_digest": result["subject_digest"],
        })
    assessment = assess_evidence_relevance(mapping_assessment, reviews)
    assessment["reviewer_identity_authenticated"] = assessment.get("status") == "UNDER_REVIEW"
    assessment["independent_review_attestations_verified"] = (
        assessment.get("status") == "UNDER_REVIEW"
    )
    assessment["review_attestations"] = verified
    assessment["review_attestation_context"] = {
        "author_id": author_id,
        "primary_operator_id": primary_operator_id,
    }
    assessment["evidence_support_established"] = False
    assessment["equivalence_established"] = False
    assessment["theorem_verified"] = False
    return assessment


def assess_attested_review_reproduction(
    review_assessment: dict[str, Any],
    reproduction: dict[str, Any],
    attestation_id: str,
    registry: ReviewAttestationRegistry,
    *,
    primary_operator_id: str,
    primary_implementation_id: str,
    primary_environment_id: str,
) -> dict[str, Any]:
    """Upgrade M67's declared replay only when the host execution attestation verifies."""
    if not isinstance(review_assessment, dict) or (
        review_assessment.get("independent_review_attestations_verified") is not True
        or review_assessment.get("reviewer_identity_authenticated") is not True
    ):
        return _review_blocked(["M66 independent reviewer attestations are not verified"])
    result = assess_review_reproduction(review_assessment, reproduction)
    if result.get("status") != "REPRODUCED_REVIEW_RECORD":
        return result
    verification = registry.verify_reproduction(
        review_assessment, reproduction, attestation_id,
        primary_operator_id=primary_operator_id,
        primary_implementation_id=primary_implementation_id,
        primary_environment_id=primary_environment_id,
    )
    if verification.get("verified") is not True:
        return {
            **result, "status": "BLOCKED",
            "errors": [verification.get("decision", "REPRODUCTION_ATTESTATION_INVALID")],
            "independent_execution_verified": False,
        }
    return {
        **result,
        "status": "INDEPENDENTLY_ATTESTED_REVIEW_REPLAY",
        "independent_execution_verified": True,
        "reproduction_attestation_id": attestation_id,
        "attestation_digest": verification["subject_digest"],
        "evidence_support_established": False,
        "equivalence_established": False,
        "theorem_verified": False,
    }


def _review_blocked(errors: list[str]) -> dict[str, Any]:
    return {
        "schema": "imia.attested-evidence-review.v1",
        "status": "BLOCKED", "errors": errors,
        "reviewer_identity_authenticated": False,
        "independent_review_attestations_verified": False,
        "evidence_support_established": False,
        "equivalence_established": False, "theorem_verified": False,
    }
