"""Versioned trust-root lifecycle policy with fail-closed resolution.

Key material is deliberately referenced, never stored here. The caller owns
secure key retrieval and cryptographic verification.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

TRUST_ROOT_SCHEMA = "imia.trust-root-record.v1"
TRUST_ROOT_REGISTRY_SCHEMA = "imia.trust-root-registry.v1"


def _time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("trust-root timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class TrustRootRecord:
    trust_root_id: str
    version: int
    key_reference: str
    algorithms: tuple[str, ...]
    activated_at: str
    expires_at: str | None = None
    revoked_at: str | None = None
    revocation_mode: str = "retroactive"
    superseded_at: str | None = None
    superseded_by: str | None = None
    schema: str = TRUST_ROOT_SCHEMA

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in ("trust_root_id", "key_reference", "activated_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            errors.append("version must be a positive integer")
        if not isinstance(self.algorithms, tuple) or not self.algorithms:
            errors.append("algorithms must be a non-empty tuple")
        elif any(not isinstance(x, str) or not x.strip() for x in self.algorithms):
            errors.append("algorithms must contain non-empty strings")
        elif len(set(self.algorithms)) != len(self.algorithms):
            errors.append("algorithms must not contain duplicates")
        if self.schema != TRUST_ROOT_SCHEMA:
            errors.append("unsupported trust-root schema")
        if self.revocation_mode not in ("retroactive", "prospective"):
            errors.append("revocation_mode must be retroactive or prospective")
        try:
            activated = _time(self.activated_at)
            for name in ("expires_at", "revoked_at", "superseded_at"):
                value = getattr(self, name)
                if value is not None:
                    moment = _time(value)
                    if name == "expires_at" and moment <= activated:
                        errors.append("expires_at must be later than activated_at")
                    if name in ("revoked_at", "superseded_at") and moment < activated:
                        errors.append(f"{name} must not precede activated_at")
        except (TypeError, ValueError):
            errors.append("trust-root lifecycle timestamps must be timezone-aware ISO timestamps")
        if self.superseded_at and not (isinstance(self.superseded_by, str) and self.superseded_by.strip()):
            errors.append("superseded_by is required when superseded_at is set")
        if self.superseded_by and not self.superseded_at:
            errors.append("superseded_at is required when superseded_by is set")
        return errors

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["algorithms"] = list(self.algorithms)
        return value


class TrustRootRegistry:
    """Append-only in-memory trust-root versions; externalize persistence and trust."""

    def __init__(self) -> None:
        self._records: dict[tuple[str, int], TrustRootRecord] = {}

    def register(self, record: TrustRootRecord) -> str:
        if not isinstance(record, TrustRootRecord):
            raise TypeError("record must be a TrustRootRecord")
        errors = record.validate()
        if errors:
            raise ValueError("invalid trust-root record: " + "; ".join(errors))
        key = (record.trust_root_id, record.version)
        if key in self._records:
            raise ValueError(f"trust-root version already registered: {key[0]} v{key[1]}")
        versions = [v for root_id, v in self._records if root_id == record.trust_root_id]
        if versions and record.version != max(versions) + 1:
            raise ValueError("trust-root versions must be registered consecutively")
        self._records[key] = record
        return self.record_digest(record)

    @staticmethod
    def record_digest(record: TrustRootRecord) -> str:
        import hashlib
        import json
        payload = json.dumps(record.to_dict(), sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def resolve(
        self, trust_root_id: str, version: int, algorithm: str, *,
        credential_issued_at: str, verification_time: str | None = None,
    ) -> dict[str, Any]:
        """Resolve an exact root version for a credential, or reject it.

        Prospective revocation rejects credentials issued at/after revoked_at.
        Retroactive revocation rejects all credentials, including historical ones.
        Supersession blocks credentials issued at/after superseded_at; it does not
        silently invalidate older credentials. Expiry is evaluated at verification.
        """
        record = self._records.get((trust_root_id, version))
        if record is None:
            return {"accepted": False, "errors": ["unknown trust-root ID/version"]}
        errors = record.validate()
        if errors:
            return {"accepted": False, "errors": errors}
        try:
            issued = _time(credential_issued_at)
            now = _time(verification_time) if verification_time else datetime.now(timezone.utc)
            activated = _time(record.activated_at)
            if issued < activated:
                errors.append("credential predates trust-root activation")
            if record.expires_at and now >= _time(record.expires_at):
                errors.append("trust root has expired")
            if algorithm not in record.algorithms:
                errors.append("algorithm is not allowed by this trust-root version")
            if record.revoked_at:
                revoked = _time(record.revoked_at)
                if record.revocation_mode == "retroactive" or issued >= revoked:
                    errors.append("trust root is revoked under its configured policy")
            if record.superseded_at and issued >= _time(record.superseded_at):
                errors.append("trust root was superseded before credential issuance")
        except (TypeError, ValueError):
            errors.append("credential or verification timestamp is invalid")
        if errors:
            return {"accepted": False, "errors": errors,
                    "trust_root_id": trust_root_id, "version": version}
        return {"accepted": True, "errors": [], "trust_root_id": trust_root_id,
                "version": version, "algorithm": algorithm,
                "key_reference": record.key_reference,
                "record_sha256": self.record_digest(record)}

    def to_dict(self) -> dict[str, Any]:
        return {"schema": TRUST_ROOT_REGISTRY_SCHEMA,
                "records": [self._records[k].to_dict() for k in sorted(self._records)]}
