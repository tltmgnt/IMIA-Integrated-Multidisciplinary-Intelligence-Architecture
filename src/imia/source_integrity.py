"""Caller-supplied source-byte fingerprints; no network or authenticity claims."""
from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
import re
from imia.evidence import EvidenceRecord


@dataclass(frozen=True)
class SourceFingerprint:
    evidence_id: str
    source_id: str
    metadata_digest: str
    content_sha256: str
    byte_length: int


def fingerprint(record: EvidenceRecord, content: bytes) -> SourceFingerprint:
    if record.validate():
        raise ValueError("invalid evidence record")
    if not isinstance(content, bytes):
        raise TypeError("content must be bytes")
    return SourceFingerprint(record.evidence_id, record.source_id, record.digest(),
                             sha256(content).hexdigest(), len(content))


def verify(record: EvidenceRecord, content: bytes, expected: SourceFingerprint) -> str:
    """Compare supplied bytes and metadata to a previously retained fingerprint."""
    if (not isinstance(expected, SourceFingerprint)
            or type(expected.byte_length) is not int or expected.byte_length < 0
            or not isinstance(expected.content_sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", expected.content_sha256)
            or not isinstance(expected.metadata_digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", expected.metadata_digest)):
        raise ValueError("invalid fingerprint")
    actual = fingerprint(record, content)
    if (actual.evidence_id != expected.evidence_id
            or actual.source_id != expected.source_id
            or not compare_digest(actual.metadata_digest, expected.metadata_digest)):
        return "metadata_mismatch"
    if (actual.byte_length != expected.byte_length
            or not compare_digest(actual.content_sha256, expected.content_sha256)):
        return "content_mismatch"
    return "match"
