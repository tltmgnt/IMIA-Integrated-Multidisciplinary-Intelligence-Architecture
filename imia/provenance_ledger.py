"""M59: hash-chained provenance and conservative independence assessment.

All identity, organization, digest and attestation values are caller supplied.
This module detects later record alteration; it does not authenticate the
original submitter or prove organizational independence.
"""
from dataclasses import dataclass
import hashlib
import json


@dataclass(frozen=True)
class Provenance:
    experiment_id: str
    executor_id: str
    organization: str
    environment_fingerprint: str
    code_digest: str
    dependency_digest: str
    attestation_ref: str


@dataclass(frozen=True)
class IndependenceAssessment:
    original_id: str
    reproduction_id: str
    status: str
    reasons: tuple


class ProvenanceLedger:
    GENESIS = "0" * 64

    def __init__(self, registry):
        self.registry = registry
        self.db = registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS provenance_events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            experiment_id TEXT NOT NULL UNIQUE,
            executor_id TEXT NOT NULL,
            organization TEXT NOT NULL,
            environment_fingerprint TEXT NOT NULL,
            code_digest TEXT NOT NULL,
            dependency_digest TEXT NOT NULL,
            attestation_ref TEXT NOT NULL,
            previous_hash TEXT NOT NULL,
            event_hash TEXT NOT NULL)""")
        self.db.commit()

    @staticmethod
    def _payload(record, previous_hash):
        return {"experiment_id": record.experiment_id,
                "executor_id": record.executor_id,
                "organization": record.organization,
                "environment_fingerprint": record.environment_fingerprint,
                "code_digest": record.code_digest,
                "dependency_digest": record.dependency_digest,
                "attestation_ref": record.attestation_ref,
                "previous_hash": previous_hash}

    @classmethod
    def _digest(cls, record, previous_hash):
        raw = json.dumps(cls._payload(record, previous_hash),
                         sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def record(self, experiment_id, executor_id, organization,
               environment_fingerprint, code_digest, dependency_digest,
               attestation_ref):
        values = (experiment_id, executor_id, organization,
                  environment_fingerprint, code_digest, dependency_digest,
                  attestation_ref)
        if not all(isinstance(value, str) and value.strip() for value in values):
            raise ValueError("complete provenance fields are required")
        self.registry.get(experiment_id)
        if not self.verify_chain():
            raise ValueError("provenance chain integrity check failed")
        previous = self.db.execute(
            "SELECT event_hash FROM provenance_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        previous_hash = previous[0] if previous else self.GENESIS
        record = Provenance(*values)
        event_hash = self._digest(record, previous_hash)
        with self.db:
            self.db.execute("""INSERT INTO provenance_events
                (experiment_id, executor_id, organization,
                 environment_fingerprint, code_digest, dependency_digest,
                 attestation_ref, previous_hash, event_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*values, previous_hash, event_hash))
        return record

    def get(self, experiment_id):
        row = self.db.execute("""SELECT experiment_id, executor_id, organization,
            environment_fingerprint, code_digest, dependency_digest, attestation_ref
            FROM provenance_events WHERE experiment_id=?""",
            (experiment_id,)).fetchone()
        if row is None:
            raise KeyError(experiment_id)
        return Provenance(*row)

    def verify_chain(self):
        rows = self.db.execute("""SELECT experiment_id, executor_id, organization,
            environment_fingerprint, code_digest, dependency_digest, attestation_ref,
            previous_hash, event_hash FROM provenance_events ORDER BY seq""").fetchall()
        previous_hash = self.GENESIS
        for row in rows:
            record = Provenance(*row[:7])
            if row[7] != previous_hash or row[8] != self._digest(record, previous_hash):
                return False
            previous_hash = row[8]
        return True

    def assess_independence(self, original_id, reproduction_id):
        if not self.verify_chain():
            return IndependenceAssessment(original_id, reproduction_id,
                                           "INTEGRITY_FAILURE",
                                           ("provenance chain validation failed",))
        try:
            if self.registry.compare(original_id, reproduction_id) != "AGREEMENT":
                return IndependenceAssessment(original_id, reproduction_id,
                                               "EVIDENCE_NOT_AGREED",
                                               ("matching scoped outputs are required",))
            original, repeat = self.get(original_id), self.get(reproduction_id)
        except KeyError:
            return IndependenceAssessment(original_id, reproduction_id,
                                           "INSUFFICIENT_PROVENANCE",
                                           ("provenance missing for one or both experiments",))
        shared = []
        if original.executor_id == repeat.executor_id:
            shared.append("same executor identity asserted")
        if original.organization == repeat.organization:
            shared.append("same organization asserted")
        if original.code_digest == repeat.code_digest:
            shared.append("same code digest")
        if original.dependency_digest == repeat.dependency_digest:
            shared.append("same dependency digest")
        if original.environment_fingerprint == repeat.environment_fingerprint:
            shared.append("same environment fingerprint")
        if shared:
            return IndependenceAssessment(original_id, reproduction_id,
                                           "NOT_INDEPENDENT", tuple(shared))
        return IndependenceAssessment(
            original_id, reproduction_id, "INDEPENDENT_WITHIN_RECORDED_DIMENSIONS",
            ("executor, organization, code, dependencies and environment differ",))
