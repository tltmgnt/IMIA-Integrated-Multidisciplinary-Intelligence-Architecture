"""Controlled, evidence-preserving diagnostic experiment orchestration.

The orchestrator runs preregistered one-variable-at-a-time diagnostics through
ReproductionEngine. It records protocol/input digests and links every result to
the reproduction ledger. Outcome labels describe compatibility, not causation.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone

from .integration_acceptance import digest
from .reproduction_engine import ReproductionEngine, ReproductionError


class DiagnosticPlanError(ValueError):
    """Invalid or under-specified diagnostic plan."""


class DiagnosticExperimentOrchestrator:
    GENESIS = "0" * 64

    def __init__(self, reproduction_engine, path=":memory:"):
        if not isinstance(reproduction_engine, ReproductionEngine):
            raise DiagnosticPlanError("a ReproductionEngine instance is required")
        self.reproduction = reproduction_engine
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS diagnostic_sessions (
            session_id TEXT PRIMARY KEY, plan_digest TEXT NOT NULL,
            protocol_digest TEXT NOT NULL, claim_id TEXT NOT NULL,
            experiment_count INTEGER NOT NULL, result_json TEXT NOT NULL,
            previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL,
            created_at TEXT NOT NULL)""")
        self.db.executescript("""
        CREATE TRIGGER IF NOT EXISTS diagnostic_sessions_no_update
        BEFORE UPDATE ON diagnostic_sessions BEGIN
            SELECT RAISE(ABORT, 'diagnostic ledger is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS diagnostic_sessions_no_delete
        BEFORE DELETE ON diagnostic_sessions BEGIN
            SELECT RAISE(ABORT, 'diagnostic ledger is append-only');
        END;
        """)
        self.db.commit()

    @staticmethod
    def _canonical(value):
        try:
            return json.dumps(value, sort_keys=True, separators=(",", ":"),
                              allow_nan=False)
        except (TypeError, ValueError):
            raise DiagnosticPlanError("plan and protocol must be finite JSON data")

    @staticmethod
    def _valid_digest(value):
        return ReproductionEngine._valid_digest(value)

    @staticmethod
    def _record_hash(record):
        raw = json.dumps(record, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _head(self):
        row = self.db.execute(
            "SELECT record_hash FROM diagnostic_sessions ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else self.GENESIS

    def run_plan(self, baseline_manifest, protocol, variants, runner, *,
                 executor_id, now=None):
        """Execute frozen variants; each variant changes exactly one declared variable.

        Required variant fields: variable, baseline_value, test_value,
        expected_output_digest. Variable names must be unique within a plan.
        The runner receives diagnostic_protocol and diagnostic_assignment in
        the manifest in addition to the reproduction manifest fields.
        """
        ReproductionEngine.validate_manifest(baseline_manifest)
        if not isinstance(protocol, dict) or not protocol:
            raise DiagnosticPlanError("a non-empty diagnostic protocol is required")
        self._canonical(protocol)
        if not isinstance(variants, list) or not variants:
            raise DiagnosticPlanError("at least one diagnostic variant is required")
        if not callable(runner):
            raise DiagnosticPlanError("runner callback required")
        if not isinstance(executor_id, str) or not executor_id.strip():
            raise DiagnosticPlanError("executor_id required")
        seen = set()
        normalized = []
        for index, variant in enumerate(variants):
            if not isinstance(variant, dict):
                raise DiagnosticPlanError("each variant must be an object")
            required = {"variable", "baseline_value", "test_value",
                        "expected_output_digest"}
            if not required.issubset(variant):
                raise DiagnosticPlanError("variant missing required fields")
            variable = variant["variable"]
            if not isinstance(variable, str) or not variable.strip():
                raise DiagnosticPlanError("variable must be a non-empty string")
            variable = variable.strip()
            if variable in seen:
                raise DiagnosticPlanError("each variant must isolate a unique variable")
            seen.add(variable)
            if variant["baseline_value"] == variant["test_value"]:
                raise DiagnosticPlanError("test_value must differ from baseline_value")
            if not self._valid_digest(variant["expected_output_digest"]):
                raise DiagnosticPlanError("expected_output_digest must be a sha256 digest")
            # The plan is intentionally limited to one changed assignment per run.
            normalized.append({
                "index": index, "variable": variable,
                "baseline_value": variant["baseline_value"],
                "test_value": variant["test_value"],
                "expected_output_digest": variant["expected_output_digest"],
            })

        frozen_protocol = json.loads(self._canonical(protocol))
        protocol_digest = digest(frozen_protocol)
        plan = {
            "baseline_manifest_digest": ReproductionEngine.validate_manifest(baseline_manifest),
            "protocol": frozen_protocol, "variants": normalized,
        }
        self._canonical(plan)
        plan_digest = digest(plan)
        session_id = str(uuid.uuid4())
        created = now or datetime.now(timezone.utc)
        if not isinstance(created, datetime) or created.tzinfo is None:
            raise DiagnosticPlanError("now must be a timezone-aware datetime")
        created_at = created.astimezone(timezone.utc).isoformat()
        results = []
        for variant in normalized:
            manifest = dict(baseline_manifest)
            manifest["experiment_id"] = (
                str(baseline_manifest["experiment_id"]) + ":diagnostic:"
                + session_id + ":" + str(variant["index"])
            )
            manifest["expected_output_digest"] = variant["expected_output_digest"]
            manifest["diagnostic_protocol"] = frozen_protocol
            manifest["diagnostic_protocol_digest"] = protocol_digest
            manifest["diagnostic_assignment"] = {
                "variable": variant["variable"],
                "baseline_value": variant["baseline_value"],
                "test_value": variant["test_value"],
                "changed_variable_count": 1,
            }
            run = self.reproduction.execute(
                manifest, runner, executor_id=executor_id, now=created
            )
            if run["status"] == "REPRODUCED":
                interpretation = "SUPPORTS_EXPECTED_BEHAVIOR"
            elif run["status"] == "FAILED":
                interpretation = "CONTRADICTS_EXPECTED_BEHAVIOR"
            else:
                interpretation = "INCONCLUSIVE"
            results.append({
                "variant_index": variant["index"],
                "variable": variant["variable"],
                "baseline_value": variant["baseline_value"],
                "test_value": variant["test_value"],
                "protocol_digest": protocol_digest,
                "reproduction_run_id": run["run_id"],
                "reproduction_record_hash": run["record_hash"],
                "reproduction_status": run["status"],
                "interpretation": interpretation,
                "output_digest": run["output_digest"],
                "error": run["error"],
                "causal_finding": False,
            })

        result = {
            "schema": "imia.diagnostic-session/1.0",
            "session_id": session_id,
            "claim_id": baseline_manifest["claim_id"],
            "created_at": created_at,
            "plan_digest": plan_digest,
            "protocol_digest": protocol_digest,
            "baseline_manifest_digest": plan["baseline_manifest_digest"],
            "experiment_count": len(results),
            "results": results,
            "hypothesis_update": {
                "status": "EVIDENCE_UPDATED_NOT_CAUSALLY_RESOLVED",
                "supporting_runs": [r["reproduction_run_id"] for r in results
                                    if r["interpretation"] == "SUPPORTS_EXPECTED_BEHAVIOR"],
                "contradicting_runs": [r["reproduction_run_id"] for r in results
                                       if r["interpretation"] == "CONTRADICTS_EXPECTED_BEHAVIOR"],
                "inconclusive_runs": [r["reproduction_run_id"] for r in results
                                      if r["interpretation"] == "INCONCLUSIVE"],
                "causation_established": False,
            },
            "revalidation_recommendation": {
                "recommended": any(r["interpretation"] != "SUPPORTS_EXPECTED_BEHAVIOR"
                                   for r in results),
                "claim_id": baseline_manifest["claim_id"],
                "automatic_claim_invalidation": False,
                "temporal_registry_mutated": False,
            },
            "epistemic_limits": [
                "Each run changes one declared assignment; unrecorded external state may still vary.",
                "A run outcome is evidence about compatibility with its expected output, not proof of causation.",
                "Runner execution provenance and isolation require deployment-level attestation.",
                "The temporal registry is not mutated; an authorized governance workflow must submit revalidation.",
            ],
        }
        with self.db:
            previous = self._head()
            record = {
                "session_id": session_id, "plan_digest": plan_digest,
                "protocol_digest": protocol_digest,
                "claim_id": baseline_manifest["claim_id"],
                "experiment_count": len(results),
                "result_json": self._canonical(result),
                "previous_hash": previous, "created_at": created_at,
            }
            record_hash = self._record_hash(record)
            self.db.execute("""INSERT INTO diagnostic_sessions
                (session_id,plan_digest,protocol_digest,claim_id,experiment_count,
                 result_json,previous_hash,record_hash,created_at)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (session_id, plan_digest, protocol_digest, baseline_manifest["claim_id"],
                 len(results), record["result_json"], previous, record_hash, created_at))
        return {**result, "ledger_record_hash": record_hash}

    def get_session(self, session_id):
        row = self.db.execute("""SELECT result_json,previous_hash,record_hash
            FROM diagnostic_sessions WHERE session_id=?""", (session_id,)).fetchone()
        if row is None:
            return None
        result = json.loads(row[0])
        result["previous_hash"] = row[1]
        result["ledger_record_hash"] = row[2]
        return result

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        rows = self.db.execute("""SELECT session_id,plan_digest,protocol_digest,
            claim_id,experiment_count,result_json,previous_hash,record_hash,created_at
            FROM diagnostic_sessions ORDER BY rowid""")
        for row in rows:
            keys = ("session_id","plan_digest","protocol_digest","claim_id",
                    "experiment_count","result_json","previous_hash","created_at")
            record = dict(zip(keys, row[:-2] + (row[-1],)))
            stored = row[-2]
            if record["previous_hash"] != previous or self._record_hash(record) != stored:
                return {"valid": False, "records_checked": checked,
                        "failed_session": record["session_id"]}
            previous, checked = stored, checked + 1
        return {"valid": True, "records_checked": checked, "head_hash": previous}

    def close(self):
        self.db.close()
