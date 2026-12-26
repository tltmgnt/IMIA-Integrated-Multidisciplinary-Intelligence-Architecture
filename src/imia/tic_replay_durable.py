"""Durable replay audit and trust-root-gated backend attestation.

SQLite provides transactional local persistence. Trust-root verification is
delegated to an explicit verifier callback; no signature algorithm is silently
assumed by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from contextlib import contextmanager
import base64
import json
from pathlib import Path
import sqlite3
from typing import Any, Callable, Mapping

from imia.trust_roots import TrustRootRegistry
from imia.trust_root_store import DurableTrustRootStore
from imia.tic_finding import canonical_finding_digest
from imia.tic_replay_governance import (
    BackendEnvironment, ReplayAuditRecord, TICBackendRegistry,
    TICReplayAuditLedger, run_governed_tic_replay,
)

DURABLE_LEDGER_SCHEMA = "imia.tic-replay-durable-ledger.v1"
ATTESTATION_SCHEMA = "imia.tic-backend-attestation.v1"


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("attestation timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class BackendAttestation:
    attestation_id: str
    backend_id: str
    backend_sha256: str
    trust_root_id: str
    algorithm: str
    issued_at: str
    expires_at: str
    signature_b64: str
    schema: str = ATTESTATION_SCHEMA
    trust_root_version: int | None = None

    def payload(self) -> dict[str, Any]:
        payload = {
            "schema": self.schema,
            "attestation_id": self.attestation_id,
            "backend_id": self.backend_id,
            "backend_sha256": self.backend_sha256,
            "trust_root_id": self.trust_root_id,
            "algorithm": self.algorithm,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
        }
        # Preserve the exact legacy v1 signed payload when the version is omitted.
        if self.trust_root_version is not None:
            payload["trust_root_version"] = self.trust_root_version
        return payload

    def validate(self) -> list[str]:
        errors = []
        for name in ("attestation_id", "backend_id", "backend_sha256",
                     "trust_root_id", "algorithm", "issued_at", "expires_at",
                     "signature_b64"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if self.schema != ATTESTATION_SCHEMA:
            errors.append("unsupported attestation schema")
        if self.trust_root_version is not None and (
            isinstance(self.trust_root_version, bool)
            or not isinstance(self.trust_root_version, int)
            or self.trust_root_version < 1
        ):
            errors.append("trust_root_version must be a positive integer when supplied")
        try:
            if len(self.backend_sha256) != 64 or any(
                c not in "0123456789abcdef" for c in self.backend_sha256
            ):
                errors.append("backend_sha256 must be a lowercase SHA-256 digest")
        except TypeError:
            errors.append("backend_sha256 must be a lowercase SHA-256 digest")
        try:
            issued, expires = _parse_time(self.issued_at), _parse_time(self.expires_at)
            if expires <= issued:
                errors.append("expires_at must be later than issued_at")
        except (TypeError, ValueError):
            errors.append("issued_at and expires_at must be timezone-aware ISO timestamps")
        try:
            base64.b64decode(self.signature_b64, validate=True)
        except (ValueError, TypeError):
            errors.append("signature_b64 must be valid base64")
        return errors


def verify_backend_attestation(
    attestation: BackendAttestation,
    environment: BackendEnvironment,
    trusted_roots: Mapping[str, Any],
    signature_verifier: Callable[[Any, bytes, bytes, str], bool],
    *, now: datetime | None = None,
    trust_root_registry: TrustRootRegistry | None = None,
    key_resolver: Callable[[str], Any] | None = None,
    trust_root_store: DurableTrustRootStore | None = None,
    trust_root_store_id: str | None = None,
) -> dict[str, Any]:
    """Verify with a legacy root, an in-memory registry, or a durable registry.

    Versioned mode requires exactly one registry source (in-memory or durable)
    and an external key resolver. A durable store verifies its local event chain
    and reconstructs the exact lifecycle projection before resolution.
    key_resolver fetches key material from an external KMS/HSM; the signature
    callback remains responsible for actual cryptographic checking.
    """
    errors = attestation.validate()
    if errors:
        return {"verified": False, "errors": errors, "trust_root_resolved": False}
    if attestation.backend_id != environment.backend_id:
        errors.append("attestation backend_id does not match registered environment")
    if attestation.backend_sha256 != environment.digest():
        errors.append("attestation backend digest does not match registered environment")
    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    try:
        if current < _parse_time(attestation.issued_at):
            errors.append("attestation is not yet valid")
        if current >= _parse_time(attestation.expires_at):
            errors.append("attestation has expired")
    except (TypeError, ValueError):
        errors.append("attestation validity window is invalid")

    # Do not contact an external key service for an already-invalid attestation.
    if errors:
        return {
            "verified": False,
            "errors": errors,
            "trust_root_resolved": False,
            **({"trust_root_version": attestation.trust_root_version}
               if attestation.trust_root_version is not None else {}),
        }

    lifecycle = None
    if trust_root_store is not None and not isinstance(trust_root_store, DurableTrustRootStore):
        errors.append("trust_root_store must be a DurableTrustRootStore")
    if trust_root_registry is not None and trust_root_store is not None:
        errors.append("supply either trust_root_registry or trust_root_store, not both")
    if trust_root_store is not None and (
        not isinstance(trust_root_store_id, str) or not trust_root_store_id.strip()
    ):
        errors.append("trust_root_store_id is required with trust_root_store")
    if trust_root_store is None and trust_root_store_id is not None:
        errors.append("trust_root_store_id requires trust_root_store")
    if errors:
        return {"verified": False, "errors": errors, "trust_root_resolved": False}

    lifecycle = None
    if attestation.trust_root_version is not None:
        if ((trust_root_registry is None and trust_root_store is None)
                or key_resolver is None):
            errors.append(
                "versioned attestation requires an in-memory or durable trust-root "
                "registry and external key resolver"
            )
            root = None
        else:
            if trust_root_store is not None:
                lifecycle = trust_root_store.resolve(
                    trust_root_store_id, attestation.trust_root_id,
                    attestation.trust_root_version, attestation.algorithm,
                    credential_issued_at=attestation.issued_at,
                    verification_time=current.isoformat(),
                )
            else:
                lifecycle = trust_root_registry.resolve(
                    attestation.trust_root_id, attestation.trust_root_version,
                    attestation.algorithm, credential_issued_at=attestation.issued_at,
                    verification_time=current.isoformat(),
                )
            if not lifecycle["accepted"]:
                errors.extend(lifecycle["errors"])
                root = None
            else:
                try:
                    root = key_resolver(lifecycle["key_reference"])
                    if root is None:
                        errors.append("external trust-root key resolver returned no key")
                except Exception as exc:
                    errors.append(f"external trust-root key resolution failed: {type(exc).__name__}")
                    root = None
    else:
        if trust_root_registry is not None or trust_root_store is not None:
            errors.append("versioned trust-root registry requires trust_root_version on attestation")
        root = trusted_roots.get(attestation.trust_root_id)
        if root is None:
            errors.append("attestation trust root is not configured")

    if errors:
        return {"verified": False, "errors": errors, "trust_root_resolved": root is not None,
                **({"trust_root_version": attestation.trust_root_version}
                   if attestation.trust_root_version is not None else {})}
    try:
        signature = base64.b64decode(attestation.signature_b64, validate=True)
        valid = signature_verifier(root, _canonical_bytes(attestation.payload()),
                                   signature, attestation.algorithm)
    except Exception as exc:
        return {"verified": False, "errors": [f"signature verifier failed: {type(exc).__name__}"],
                "trust_root_resolved": True}
    if valid is not True:
        return {"verified": False, "errors": ["cryptographic signature verification failed"],
                "trust_root_resolved": True}
    return {"verified": True, "errors": [], "trust_root_resolved": True,
            "trust_root_id": attestation.trust_root_id,
            **({"trust_root_version": attestation.trust_root_version,
                "trust_root_record_sha256": lifecycle["record_sha256"]}
               if lifecycle is not None else {}),
            "backend_id": environment.backend_id,
            "backend_sha256": environment.digest(),
            "attestation_id": attestation.attestation_id,
            "algorithm": attestation.algorithm}


class SQLiteTICReplayAuditLedger:
    """Transactional durable audit ledger with optional external-head rollback check."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS replay_audit (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    replay_id TEXT NOT NULL UNIQUE,
                    previous_entry_sha256 TEXT,
                    record_json TEXT NOT NULL,
                    entry_sha256 TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS ledger_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            connection.execute(
                "INSERT OR IGNORE INTO ledger_metadata(key, value) VALUES (?, ?)",
                ("schema", DURABLE_LEDGER_SCHEMA))

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            yield connection
        finally:
            connection.close()

    def append(self, record: ReplayAuditRecord) -> dict[str, Any]:
        if not isinstance(record, ReplayAuditRecord):
            raise TypeError("record must be a ReplayAuditRecord")
        errors = record.validate()
        if errors:
            raise ValueError("invalid replay audit record: " + "; ".join(errors))
        record_json = _canonical_bytes(record.to_dict()).decode("utf-8")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                row = connection.execute(
                    "SELECT entry_sha256 FROM replay_audit ORDER BY sequence DESC LIMIT 1"
                ).fetchone()
                previous = row["entry_sha256"] if row else None
                envelope = {"previous_entry_sha256": previous, "record": record.to_dict()}
                entry_digest = canonical_finding_digest(envelope)
                cursor = connection.execute(
                    """INSERT INTO replay_audit
                       (replay_id, previous_entry_sha256, record_json, entry_sha256)
                       VALUES (?, ?, ?, ?)""",
                    (record.replay_id, previous, record_json, entry_digest))
                sequence = cursor.lastrowid
                connection.execute("COMMIT")
            except Exception:
                connection.execute("ROLLBACK")
                raise
        return {"sequence": sequence, **envelope, "entry_sha256": entry_digest}

    def verify(self, expected_checkpoint: Mapping[str, Any] | None = None) -> dict[str, Any]:
        errors = []
        previous = None
        count = 0
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT sequence, previous_entry_sha256, record_json, entry_sha256 "
                "FROM replay_audit ORDER BY sequence"
            ).fetchall()
        for row in rows:
            count += 1
            try:
                record = json.loads(row["record_json"])
                envelope = {"previous_entry_sha256": previous, "record": record}
                expected = canonical_finding_digest(envelope)
                if row["previous_entry_sha256"] != previous:
                    errors.append(f"sequence {row['sequence']}: previous digest mismatch")
                if row["entry_sha256"] != expected:
                    errors.append(f"sequence {row['sequence']}: entry digest mismatch")
                previous = row["entry_sha256"]
            except (ValueError, TypeError, KeyError) as exc:
                errors.append(f"sequence {row['sequence']}: invalid record ({type(exc).__name__})")
                previous = row["entry_sha256"]
        rollback_detected = False
        if expected_checkpoint is not None:
            expected_count = expected_checkpoint.get("record_count")
            expected_head = expected_checkpoint.get("head_sha256")
            rollback_detected = expected_count != count or expected_head != previous
            if rollback_detected:
                errors.append("ledger differs from independently retained checkpoint")
        return {"valid": not errors, "errors": errors, "record_count": count,
                "head_sha256": previous, "rollback_detected": rollback_detected,
                "checkpoint_checked": expected_checkpoint is not None,
                "authentication_established": False}

    def checkpoint(self) -> dict[str, Any]:
        """Return a checkpoint that callers must retain independently."""
        verified = self.verify()
        if not verified["valid"]:
            raise ValueError("cannot checkpoint an invalid ledger")
        return {"schema": DURABLE_LEDGER_SCHEMA,
                "record_count": verified["record_count"],
                "head_sha256": verified["head_sha256"]}

    def export_records(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT sequence, previous_entry_sha256, record_json, entry_sha256 "
                "FROM replay_audit ORDER BY sequence"
            ).fetchall()
        return [{"sequence": row["sequence"],
                 "previous_entry_sha256": row["previous_entry_sha256"],
                 "record": json.loads(row["record_json"]),
                 "entry_sha256": row["entry_sha256"]} for row in rows]


def run_attested_durable_tic_replay(
    finding: Any, artifact: dict[str, Any], store_dir: str | Path,
    configuration: dict[str, Any], backend_registry: TICBackendRegistry,
    backend_id: str, runner: Callable[..., Any], audit_ledger: TICReplayAuditLedger,
    durable_ledger: SQLiteTICReplayAuditLedger,
    attestation: BackendAttestation, trusted_roots: Mapping[str, Any],
    signature_verifier: Callable[[Any, bytes, bytes, str], bool],
    *, replay_id: str, started_at: str, completed_at: str,
    trust_root_registry: TrustRootRegistry | None = None,
    key_resolver: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    environment = backend_registry.resolve(backend_id)
    verification = verify_backend_attestation(
        attestation, environment, trusted_roots, signature_verifier,
        trust_root_registry=trust_root_registry, key_resolver=key_resolver)
    if not verification["verified"]:
        raise ValueError("backend attestation rejected: " + "; ".join(verification["errors"]))
    result = run_governed_tic_replay(
        finding, artifact, store_dir, configuration, backend_registry, backend_id,
        runner, audit_ledger, replay_id=replay_id, started_at=started_at,
        completed_at=completed_at)
    durable_record = ReplayAuditRecord(**audit_ledger.to_dict()["entries"][-1]["record"])
    durable_entry = durable_ledger.append(durable_record)
    return {**result, "backend_attestation": verification,
            "durable_audit_entry": durable_entry,
            "durable_ledger_verification": durable_ledger.verify()}
