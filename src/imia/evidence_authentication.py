"""Content-addressed evidence manifests and HMAC reviewer attestations.

HMAC authenticates possession of a shared secret, not a person's legal identity.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
from typing import Any, Callable, Mapping
from urllib.parse import urlparse

MANIFEST_SCHEMA = "imia.evidence-artifact-manifest.v1"
ATTESTATION_SCHEMA = "imia.reviewer-attestation.hmac-sha256.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _required(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def _digest(value: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(
        c not in "0123456789abcdef" for c in value.lower()
    ):
        raise ValueError("content_sha256 must be a SHA-256 hex digest")
    return value.lower()


@dataclass(frozen=True)
class EvidenceArtifactManifest:
    evidence_id: str
    source_uri: str
    media_type: str
    version: str
    content_sha256: str
    observed_at: str
    retrieval_method: str
    source_identity: str
    provenance: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("evidence_id", "source_uri", "media_type", "version",
                     "observed_at", "retrieval_method", "source_identity"):
            _required(name, getattr(self, name))
        parsed = urlparse(self.source_uri)
        if parsed.scheme not in {"https", "http", "urn", "file"}:
            raise ValueError("source_uri must use http(s), urn, or controlled file URI")
        _digest(self.content_sha256)
        if not isinstance(self.provenance, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.provenance
        ):
            raise ValueError("provenance must be a tuple of non-empty references")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": MANIFEST_SCHEMA, "evidence_id": self.evidence_id,
            "source_uri": self.source_uri, "media_type": self.media_type,
            "version": self.version, "content_sha256": self.content_sha256.lower(),
            "observed_at": self.observed_at, "retrieval_method": self.retrieval_method,
            "source_identity": self.source_identity, "provenance": list(self.provenance),
        }

    @property
    def manifest_sha256(self) -> str:
        return hashlib.sha256(_canonical(self.to_dict())).hexdigest()

    def verify_content(self, content: bytes) -> bool:
        if not isinstance(content, bytes):
            raise TypeError("content must be bytes")
        return hmac.compare_digest(hashlib.sha256(content).hexdigest(), self.content_sha256.lower())


def create_manifest(*, evidence_id: str, content: bytes, source_uri: str,
                    media_type: str, version: str, observed_at: str,
                    retrieval_method: str, source_identity: str,
                    provenance: tuple[str, ...] = ()) -> EvidenceArtifactManifest:
    if not isinstance(content, bytes):
        raise TypeError("content must be bytes")
    return EvidenceArtifactManifest(
        evidence_id, source_uri, media_type, version,
        hashlib.sha256(content).hexdigest(), observed_at, retrieval_method,
        source_identity, provenance,
    )


def _attestation_payload(*, claim_id: str, reviewer: str, review_digest: str,
                         evidence_version_digest: str, scope: str, issued_at: str,
                         key_id: str) -> dict[str, str]:
    return {
        "schema": ATTESTATION_SCHEMA, "claim_id": _required("claim_id", claim_id),
        "reviewer": _required("reviewer", reviewer),
        "review_digest": _digest(review_digest),
        "evidence_version_digest": _digest(evidence_version_digest),
        "scope": _required("scope", scope), "issued_at": _required("issued_at", issued_at),
        "key_id": _required("key_id", key_id), "algorithm": "HMAC-SHA256",
    }


def create_reviewer_attestation(*, claim_id: str, reviewer: str, review_digest: str,
                                evidence_version_digest: str, scope: str, issued_at: str,
                                key_id: str, secret: bytes) -> dict[str, str]:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("HMAC secret must be at least 32 bytes")
    payload = _attestation_payload(
        claim_id=claim_id, reviewer=reviewer, review_digest=review_digest,
        evidence_version_digest=evidence_version_digest, scope=scope,
        issued_at=issued_at, key_id=key_id,
    )
    signature = hmac.new(secret, _canonical(payload), hashlib.sha256).hexdigest()
    return {**payload, "signature": signature}


def verify_reviewer_attestation(attestation: Mapping[str, Any], *,
                                key_resolver: Callable[[str], bytes | None],
                                expected_claim_id: str, expected_reviewer: str,
                                expected_review_digest: str,
                                expected_evidence_version_digest: str,
                                expected_scope: str) -> dict[str, Any]:
    if not isinstance(attestation, Mapping):
        return {"valid": False, "reason": "attestation must be a mapping"}
    try:
        payload = _attestation_payload(
            claim_id=attestation.get("claim_id"), reviewer=attestation.get("reviewer"),
            review_digest=attestation.get("review_digest"),
            evidence_version_digest=attestation.get("evidence_version_digest"),
            scope=attestation.get("scope"), issued_at=attestation.get("issued_at"),
            key_id=attestation.get("key_id"),
        )
        if attestation.get("schema") != ATTESTATION_SCHEMA or attestation.get(
            "algorithm"
        ) != "HMAC-SHA256":
            raise ValueError("unsupported attestation schema or algorithm")
        expected = {
            "claim_id": expected_claim_id, "reviewer": expected_reviewer,
            "review_digest": expected_review_digest,
            "evidence_version_digest": expected_evidence_version_digest,
            "scope": expected_scope,
        }
        if any(payload[key] != value for key, value in expected.items()):
            return {"valid": False, "reason": "attestation context mismatch"}
        secret = key_resolver(payload["key_id"])
        if not isinstance(secret, bytes) or len(secret) < 32:
            return {"valid": False, "reason": "unknown or unusable key"}
        supplied = attestation.get("signature")
        if not isinstance(supplied, str):
            return {"valid": False, "reason": "missing signature"}
        actual = hmac.new(secret, _canonical(payload), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(actual, supplied):
            return {"valid": False, "reason": "signature mismatch"}
        return {"valid": True, "key_id": payload["key_id"],
                "algorithm": "HMAC-SHA256", "reviewer_identity_authenticated": False}
    except (TypeError, ValueError, KeyError) as exc:
        return {"valid": False, "reason": str(exc)}
