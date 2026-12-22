"""Portable append-only verification evidence ledger.

Records bind evidence to exact theorem and artifact identities. Hash chaining
detects accidental alteration/reordering; it does not authenticate a submitter,
prove a verifier ran, or establish mathematical truth.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Optional

_SHA = re.compile(r"^[0-9a-f]{64}$")
_OUTCOMES = frozenset({"OBSERVED", "SUPPORTED", "CONTRADICTED", "INCONCLUSIVE",
                       "VERIFIED", "REJECTED"})
_KINDS = frozenset({"PROOF_RUN", "LEAN_INSPECTION", "REPRODUCTION", "REVIEW",
                    "COUNTEREXAMPLE", "EXPERIMENT", "AUDIT", "OTHER"})
_GENESIS = "0" * 64


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name, optional=False):
    if optional and value is None:
        return
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError(name + " must be lowercase SHA-256")


def _utc(value, name):
    _required(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(name + " must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise ValueError(name + " must be timezone-aware UTC")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class VerificationEvidenceRecord:
    evidence_id: str
    sequence: int
    recorded_at_utc: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    gap_id: Optional[str]
    obligation_id: Optional[str]
    candidate_id: str
    source_sha256: str
    artifact_sha256: str
    evidence_kind: str
    outcome: str
    verification_method: str
    verifier_id: str
    verifier_report_sha256: Optional[str]
    provenance_ref: str
    environment_sha256: Optional[str]
    policy_sha256: Optional[str]
    supersedes_evidence_id: Optional[str]
    previous_record_sha256: str
    record_sha256: str

    def unsigned_payload(self):
        payload = asdict(self)
        payload.pop("record_sha256")
        return payload

    def validate(self):
        for name in ("evidence_id", "problem_id", "statement_id", "candidate_id",
                     "evidence_kind", "outcome", "verification_method",
                     "verifier_id", "provenance_ref"):
            _required(getattr(self, name), name)
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("sequence must be a positive integer")
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be a positive integer")
        _utc(self.recorded_at_utc, "recorded_at_utc")
        for name in ("statement_sha256", "source_sha256", "artifact_sha256",
                     "previous_record_sha256", "record_sha256"):
            _sha(getattr(self, name), name)
        for name in ("verifier_report_sha256", "environment_sha256", "policy_sha256"):
            _sha(getattr(self, name), name, optional=True)
        if self.gap_id is not None:
            _required(self.gap_id, "gap_id")
        if self.obligation_id is not None:
            _required(self.obligation_id, "obligation_id")
        if self.supersedes_evidence_id is not None:
            _required(self.supersedes_evidence_id, "supersedes_evidence_id")
        if self.evidence_kind not in _KINDS:
            raise ValueError("unsupported evidence_kind")
        if self.outcome not in _OUTCOMES:
            raise ValueError("unsupported outcome")
        if self.outcome == "VERIFIED" and (
            self.verifier_report_sha256 is None or not self.provenance_ref.strip()
        ):
            raise ValueError("VERIFIED outcome requires a verifier report digest and provenance reference")
        if _digest(self.unsigned_payload()) != self.record_sha256:
            raise ValueError("record digest mismatch")
        return self


@dataclass(frozen=True)
class VerificationEvidenceLedger:
    records: tuple[VerificationEvidenceRecord, ...] = ()

    def validate(self):
        if not isinstance(self.records, tuple):
            raise ValueError("records must be an immutable tuple")
        ids = set()
        prior = _GENESIS
        for index, record in enumerate(self.records, 1):
            record.validate()
            if record.sequence != index:
                raise ValueError("ledger sequence is discontinuous")
            if record.previous_record_sha256 != prior:
                raise ValueError("hash chain predecessor mismatch")
            if record.evidence_id in ids:
                raise ValueError("duplicate or replayed evidence_id")
            ids.add(record.evidence_id)
            prior = record.record_sha256
        _validate_supersession(self.records)
        return self

    def append(self, *, evidence_id, recorded_at_utc, problem_id, statement_id,
               statement_version, statement_sha256, candidate_id, source_sha256,
               artifact_sha256, evidence_kind, outcome, verification_method,
               verifier_id, provenance_ref, gap_id=None, obligation_id=None,
               verifier_report_sha256=None, environment_sha256=None,
               policy_sha256=None, supersedes_evidence_id=None):
        self.validate()
        if any(x.evidence_id == evidence_id for x in self.records):
            raise ValueError("duplicate or replayed evidence_id")
        if supersedes_evidence_id is not None:
            _validate_supersedes_target(self.records, supersedes_evidence_id,
                                        problem_id, statement_id)
        previous = self.records[-1].record_sha256 if self.records else _GENESIS
        payload = dict(
            evidence_id=evidence_id, sequence=len(self.records) + 1,
            recorded_at_utc=recorded_at_utc, problem_id=problem_id,
            statement_id=statement_id, statement_version=statement_version,
            statement_sha256=statement_sha256, gap_id=gap_id,
            obligation_id=obligation_id, candidate_id=candidate_id,
            source_sha256=source_sha256, artifact_sha256=artifact_sha256,
            evidence_kind=evidence_kind, outcome=outcome,
            verification_method=verification_method, verifier_id=verifier_id,
            verifier_report_sha256=verifier_report_sha256,
            provenance_ref=provenance_ref, environment_sha256=environment_sha256,
            policy_sha256=policy_sha256,
            supersedes_evidence_id=supersedes_evidence_id,
            previous_record_sha256=previous,
        )
        record = VerificationEvidenceRecord(**payload, record_sha256=_digest(payload))
        updated = VerificationEvidenceLedger(self.records + (record,))
        updated.validate()
        return updated, record

    def to_json(self):
        self.validate()
        return _canonical({"schema": "imia.verification-evidence-ledger.v1",
                           "records": [asdict(x) for x in self.records]}).decode("utf-8")

    @classmethod
    def from_json(cls, value):
        try:
            payload = json.loads(value)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid ledger JSON") from exc
        if not isinstance(payload, dict) or payload.get("schema") != "imia.verification-evidence-ledger.v1":
            raise ValueError("unsupported ledger schema")
        if set(payload) != {"schema", "records"} or not isinstance(payload["records"], list):
            raise ValueError("invalid ledger snapshot shape")
        try:
            ledger = cls(tuple(VerificationEvidenceRecord(**row) for row in payload["records"]))
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid ledger record") from exc
        return ledger.validate()

    def export_audit(self, *, current_bindings=None):
        self.validate()
        current_bindings = current_bindings or {}
        rows = []
        superseded = {x.supersedes_evidence_id for x in self.records
                      if x.supersedes_evidence_id}
        for record in self.records:
            stale_reasons = []
            for field in ("problem_id", "statement_id", "statement_version",
                          "statement_sha256", "source_sha256", "environment_sha256",
                          "policy_sha256"):
                if field in current_bindings and getattr(record, field) != current_bindings[field]:
                    stale_reasons.append(field)
            row = asdict(record)
            row["lifecycle"] = ("SUPERSEDED" if record.evidence_id in superseded
                                else "ACTIVE")
            row["stale"] = bool(stale_reasons)
            row["stale_reasons"] = sorted(stale_reasons)
            rows.append(row)
        payload = {"schema": "imia.verification-evidence-audit.v1",
                   "record_count": len(rows), "records": rows,
                   "ledger_tip_sha256": self.records[-1].record_sha256 if self.records else _GENESIS,
                   "proof_validity": "NOT_VERIFIED",
                   "theorem_resolution": "NOT_ASSESSED",
                   "claim_state_mutated": False}
        return {**payload, "export_sha256": _digest(payload)}


def _validate_supersedes_target(records, target_id, problem_id, statement_id):
    targets = [x for x in records if x.evidence_id == target_id]
    if len(targets) != 1:
        raise ValueError("supersession target must exist exactly once")
    target = targets[0]
    if (target.problem_id, target.statement_id) != (problem_id, statement_id):
        raise ValueError("cannot supersede evidence for another theorem")
    if any(x.supersedes_evidence_id == target_id for x in records):
        raise ValueError("evidence record already has a successor")


def _validate_supersession(records):
    ids = {x.evidence_id for x in records}
    successors = set()
    for record in records:
        target = record.supersedes_evidence_id
        if target is None:
            continue
        if target not in ids or target == record.evidence_id:
            raise ValueError("invalid supersession reference")
        if target in successors:
            raise ValueError("supersession target has multiple successors")
        successors.add(target)
        old = next(x for x in records if x.evidence_id == target)
        if (old.problem_id, old.statement_id) != (record.problem_id, record.statement_id):
            raise ValueError("cross-theorem supersession is forbidden")
        if old.sequence >= record.sequence:
            raise ValueError("supersession must point backward")


def verify_audit_export(export):
    if not isinstance(export, dict):
        raise ValueError("audit export must be an object")
    payload = dict(export)
    supplied = payload.pop("export_sha256", None)
    _sha(supplied, "export_sha256")
    if _digest(payload) != supplied:
        raise ValueError("audit export digest mismatch")
    if payload.get("schema") != "imia.verification-evidence-audit.v1":
        raise ValueError("unsupported audit export schema")
    rows = payload.get("records")
    if not isinstance(rows, list) or payload.get("record_count") != len(rows):
        raise ValueError("audit export record count mismatch")
    ledger_rows = [{k: v for k, v in row.items()
                    if k not in {"lifecycle", "stale", "stale_reasons"}}
                   for row in rows]
    ledger = VerificationEvidenceLedger(tuple(VerificationEvidenceRecord(**x)
                                               for x in ledger_rows))
    ledger.validate()
    expected_tip = ledger.records[-1].record_sha256 if ledger.records else _GENESIS
    if payload.get("ledger_tip_sha256") != expected_tip:
        raise ValueError("audit export tip mismatch")
    return True
