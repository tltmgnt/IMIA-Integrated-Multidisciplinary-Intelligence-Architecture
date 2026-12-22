"""Approved experiment execution and evidence handoff.

This orchestration layer binds a reviewed Milestone 21 design to the existing
ReproductionEngine and EvidenceWeightedRevalidation interfaces. A deployment
supplies an isolated runner and explicit outcome-to-hypothesis interpretation
map. It does not make governance decisions or assert scientific truth.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone

from .reproduction_engine import ReproductionEngine
from .hypothesis_evidence import EvidenceWeightedRevalidation


class ExperimentIntegrationError(ValueError):
    """Invalid approval, design, execution, or evidence handoff."""


VALID_OUTCOMES = {"SUPPORTS", "CONTRADICTS", "INCONCLUSIVE"}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise ExperimentIntegrationError("values must be finite JSON-compatible data")


class ExperimentalEvidenceIntegration:
    GENESIS = "0" * 64

    def __init__(self, reproduction_engine, evidence_registry, path=":memory:"):
        if not isinstance(reproduction_engine, ReproductionEngine):
            raise ExperimentIntegrationError("ReproductionEngine instance required")
        if not isinstance(evidence_registry, EvidenceWeightedRevalidation):
            raise ExperimentIntegrationError("EvidenceWeightedRevalidation instance required")
        self.reproduction = reproduction_engine
        self.evidence = evidence_registry
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS experiment_integrations(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, integration_id TEXT UNIQUE NOT NULL,
          record_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
          record_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS experiment_integrations_no_update
        BEFORE UPDATE ON experiment_integrations BEGIN SELECT RAISE(ABORT,'append-only'); END;
        CREATE TRIGGER IF NOT EXISTS experiment_integrations_no_delete
        BEFORE DELETE ON experiment_integrations BEGIN SELECT RAISE(ABORT,'append-only'); END;
        """)
        self.db.commit()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise ExperimentIntegrationError(field + " must be non-empty text")
        return value.strip()

    @staticmethod
    def _record_hash(record):
        return hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()

    def execute_approved(self, *, design_report, experiment_id, approval,
                         manifest, runner, executor_id, evidence_profiles,
                         interpretation_by_status, now=None,
                         stale_after_days=None):
        if not isinstance(design_report, dict) or design_report.get("schema") != "imia.discriminating-experiment-design/1.0":
            raise ExperimentIntegrationError("valid Milestone 21 design report required")
        experiment_id = self._text(experiment_id, "experiment_id")
        candidates = design_report.get("ranked_experiments", [])
        candidate = next((x for x in candidates if x.get("experiment_id") == experiment_id), None)
        if candidate is None:
            raise ExperimentIntegrationError("selected experiment is not present in design report")
        if not isinstance(approval, dict) or approval.get("status") != "ACCEPTED":
            raise ExperimentIntegrationError("explicit accepted human protocol approval required")
        if approval.get("experiment_id") != experiment_id:
            raise ExperimentIntegrationError("approval does not match selected experiment")
        self._text(approval.get("reviewer"), "approval reviewer")
        self._text(approval.get("receipt_id"), "approval receipt_id")
        if not isinstance(manifest, dict):
            raise ExperimentIntegrationError("reproduction manifest required")
        if manifest.get("experiment_id") != experiment_id:
            raise ExperimentIntegrationError("manifest experiment_id must match approved design")
        claim_ids = design_report.get("claim_ids", [])
        if manifest.get("claim_id") not in claim_ids:
            raise ExperimentIntegrationError("manifest claim_id must be represented in the design report")
        if not callable(runner):
            raise ExperimentIntegrationError("deployment-provided runner required")
        executor_id = self._text(executor_id, "executor_id")
        hypothesis_ids = design_report.get("hypothesis_ids", [])
        if not isinstance(evidence_profiles, dict) or set(evidence_profiles) != set(hypothesis_ids):
            raise ExperimentIntegrationError("evidence profiles must cover every design hypothesis")
        # Validate every profile and assessment option before invoking the runner;
        # this avoids preventable partial execution/evidence writes from bad inputs.
        for hypothesis_id, profile in evidence_profiles.items():
            if not isinstance(profile, dict):
                raise ExperimentIntegrationError("each evidence profile must be an object")
            for field in ("quality", "independence"):
                value = profile.get(field)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= float(value) <= 1:
                    raise ExperimentIntegrationError(field + " must be numeric and between 0 and 1")
            self._text(profile.get("source_ref"), "source_ref")
        if stale_after_days is not None and (isinstance(stale_after_days, bool) or not isinstance(stale_after_days, int) or stale_after_days < 0):
            raise ExperimentIntegrationError("stale_after_days must be a non-negative integer")
        if not isinstance(interpretation_by_status, dict) or set(interpretation_by_status) != {"REPRODUCED", "FAILED", "INCONCLUSIVE"}:
            raise ExperimentIntegrationError("interpretation map must define REPRODUCED, FAILED, and INCONCLUSIVE")
        for status, mapping in interpretation_by_status.items():
            if not isinstance(mapping, dict) or set(mapping) != set(hypothesis_ids):
                raise ExperimentIntegrationError("each status interpretation must cover every hypothesis")
            if any(outcome not in VALID_OUTCOMES for outcome in mapping.values()):
                raise ExperimentIntegrationError("unsupported evidence interpretation")
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ExperimentIntegrationError("now must be timezone-aware")

        # Execution is intentionally gated by a concrete approval receipt.
        run = self.reproduction.execute(manifest, runner, executor_id=executor_id, now=timestamp)
        interpretations = interpretation_by_status[run["status"]]
        evidence_records = []
        for hypothesis_id in hypothesis_ids:
            profile = evidence_profiles[hypothesis_id]
            if not isinstance(profile, dict):
                raise ExperimentIntegrationError("each evidence profile must be an object")
            quality, independence = profile.get("quality"), profile.get("independence")
            source_ref = self._text(profile.get("source_ref"), "source_ref")
            # A source digest binds the evidence record to the actual reproduction ledger entry.
            outcome = interpretations[hypothesis_id]
            evidence_id = str(uuid.uuid4())
            record = self.evidence.add_evidence(
                evidence_id=evidence_id, claim_id=manifest["claim_id"],
                hypothesis_id=hypothesis_id, outcome=outcome,
                quality=quality, independence=independence,
                source_ref=source_ref, source_digest=run["record_hash"],
                recorded_at=timestamp,
                metadata={
                    "design_report_id": design_report["report_id"],
                    "experiment_id": experiment_id,
                    "reproduction_run_id": run["run_id"],
                    "reproduction_status": run["status"],
                    "reproduction_output_digest": run["output_digest"],
                    "approval_receipt_id": approval["receipt_id"],
                    "runner_executor_id": executor_id,
                })
            evidence_records.append(record)

        assessments = [self.evidence.assess(
            claim_id=manifest["claim_id"], hypothesis_id=h,
            now=timestamp, stale_after_days=stale_after_days)
            for h in hypothesis_ids]
        integration_id = str(uuid.uuid4())
        created_at = timestamp.astimezone(timezone.utc).isoformat()
        payload = {
            "schema": "imia.experimental-evidence-integration/1.0",
            "integration_id": integration_id,
            "design_report_id": design_report["report_id"],
            "experiment_id": experiment_id,
            "claim_id": manifest["claim_id"],
            "approval": {"reviewer": approval["reviewer"],
                         "receipt_id": approval["receipt_id"],
                         "status": "ACCEPTED"},
            "reproduction": {
                "run_id": run["run_id"], "status": run["status"],
                "manifest_digest": run["manifest_digest"],
                "output_digest": run["output_digest"],
                "record_hash": run["record_hash"],
            },
            "evidence_records": evidence_records,
            "assessments": assessments,
            "claim_state_changed": False,
            "governance_transition_submitted": False,
            "scientific_resolution_established": False,
            "created_at": created_at,
            "epistemic_limits": [
                "Approval receipt is an application-level record; this module does not authenticate reviewer identity.",
                "The runner must be isolated and independently attested by deployment infrastructure.",
                "Reproduction means output digest matched the declared expected digest; it is not independent replication.",
                "Outcome-to-hypothesis mappings are preregistered caller interpretations, not inferred by this module.",
                "Evidence weights and assessments are metadata summaries, not posterior probabilities or scientific truth.",
                "No claim state is changed and no governance transition is submitted."
            ],
        }
        _canonical(payload)
        previous_row = self.db.execute("SELECT record_hash FROM experiment_integrations ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else self.GENESIS
        record = {"payload": payload, "previous_hash": previous}
        record_hash = self._record_hash(record)
        with self.db:
            self.db.execute("INSERT INTO experiment_integrations(integration_id,record_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                (integration_id, _canonical(payload), previous, record_hash, created_at))
        return {**payload, "previous_hash": previous, "integration_record_hash": record_hash}

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        for integration_id, raw, prev, stored in self.db.execute(
            "SELECT integration_id,record_json,previous_hash,record_hash FROM experiment_integrations ORDER BY seq"):
            actual = self._record_hash({"payload": json.loads(raw), "previous_hash": prev})
            if prev != previous or actual != stored:
                return {"valid": False, "records_checked": checked,
                        "failed_integration": integration_id}
            previous, checked = stored, checked + 1
        return {"valid": True, "records_checked": checked, "head_hash": previous}

    def close(self):
        self.db.close()
