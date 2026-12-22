"""Controlled interfaces for auditable computational reproduction.

The engine never executes a shell command or evaluates manifest-provided code.
A deployment supplies a runner callback that must execute in an isolated,
resource-limited environment and return JSON-serializable outputs.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone

from .integration_acceptance import digest


class ReproductionError(ValueError):
    """Invalid reproduction manifest, result, or ledger record."""


class ReproductionEngine:
    GENESIS = "0" * 64
    REQUIRED_DIGESTS = ("code_digest", "dataset_digest", "environment_digest")

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS reproduction_runs (
            run_id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL, claim_id TEXT NOT NULL,
            manifest_digest TEXT NOT NULL, code_digest TEXT NOT NULL,
            dataset_digest TEXT NOT NULL, environment_digest TEXT NOT NULL,
            output_digest TEXT, expected_output_digest TEXT, status TEXT NOT NULL,
            executor_id TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT NOT NULL,
            error TEXT, previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL)""")
        self.db.executescript("""
        CREATE TRIGGER IF NOT EXISTS reproduction_runs_no_update
        BEFORE UPDATE ON reproduction_runs BEGIN
            SELECT RAISE(ABORT, 'reproduction ledger is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS reproduction_runs_no_delete
        BEFORE DELETE ON reproduction_runs BEGIN
            SELECT RAISE(ABORT, 'reproduction ledger is append-only');
        END;
        """)
        self.db.commit()

    @staticmethod
    def _canonical(value):
        try:
            return json.dumps(value, sort_keys=True, separators=(",", ":"),
                              allow_nan=False).encode("utf-8")
        except (TypeError, ValueError):
            raise ReproductionError("manifest and outputs must be finite JSON data")

    @staticmethod
    def _valid_digest(value):
        if not isinstance(value, str) or not value.startswith("sha256:"):
            return False
        raw = value[7:]
        return len(raw) == 64 and all(c in "0123456789abcdef" for c in raw)

    @classmethod
    def validate_manifest(cls, manifest):
        if not isinstance(manifest, dict):
            raise ReproductionError("manifest must be an object")
        required = {"experiment_id", "claim_id", *cls.REQUIRED_DIGESTS}
        if not required.issubset(manifest):
            raise ReproductionError("manifest missing required identifiers or digests")
        for field in ("experiment_id", "claim_id"):
            if not isinstance(manifest[field], str) or not manifest[field].strip():
                raise ReproductionError(field + " must be a non-empty string")
        for field in cls.REQUIRED_DIGESTS:
            if not cls._valid_digest(manifest[field]):
                raise ReproductionError(field + " must be a sha256 digest")
        expected = manifest.get("expected_output_digest")
        if expected is not None and not cls._valid_digest(expected):
            raise ReproductionError("expected_output_digest must be a sha256 digest")
        cls._canonical(manifest)
        return digest(manifest)

    def _head(self):
        row = self.db.execute(
            "SELECT record_hash FROM reproduction_runs ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else self.GENESIS

    @staticmethod
    def _record_hash(record):
        raw = json.dumps(record, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def execute(self, manifest, runner, *, executor_id, now=None):
        """Invoke a deployment-provided runner and persist its observed result."""
        manifest_digest = self.validate_manifest(manifest)
        if not callable(runner):
            raise ReproductionError("runner callback required")
        if not isinstance(executor_id, str) or not executor_id.strip():
            raise ReproductionError("executor_id required")
        started = now or datetime.now(timezone.utc)
        if started.tzinfo is None:
            raise ReproductionError("timestamp must be timezone-aware")
        started_at = started.astimezone(timezone.utc).isoformat()
        run_id = str(uuid.uuid4())
        output_digest, error, status = None, None, "INCONCLUSIVE"
        completed = started
        try:
            result = runner(json.loads(self._canonical(manifest)))
            if not isinstance(result, dict):
                raise ReproductionError("runner must return a JSON object")
            self._canonical(result)
            output_digest = "sha256:" + hashlib.sha256(self._canonical(result)).hexdigest()
            expected = manifest.get("expected_output_digest")
            if expected is None:
                status = "INCONCLUSIVE"
                error = "expected_output_digest not supplied; no comparison possible"
            else:
                status = "REPRODUCED" if output_digest == expected else "FAILED"
        except Exception as exc:
            status = "INCONCLUSIVE"
            error = (type(exc).__name__ + ": " + str(exc))[:1000]
        completed = datetime.now(timezone.utc)
        completed_at = completed.isoformat()
        expected = manifest.get("expected_output_digest")
        with self.db:
            previous = self._head()
            record = {
                "run_id": run_id, "experiment_id": manifest["experiment_id"],
                "claim_id": manifest["claim_id"], "manifest_digest": manifest_digest,
                "code_digest": manifest["code_digest"],
                "dataset_digest": manifest["dataset_digest"],
                "environment_digest": manifest["environment_digest"],
                "output_digest": output_digest, "expected_output_digest": expected,
                "status": status, "executor_id": executor_id,
                "started_at": started_at, "completed_at": completed_at,
                "error": error, "previous_hash": previous,
            }
            record_hash = self._record_hash(record)
            self.db.execute("""INSERT INTO reproduction_runs
                (run_id,experiment_id,claim_id,manifest_digest,code_digest,dataset_digest,
                 environment_digest,output_digest,expected_output_digest,status,executor_id,
                 started_at,completed_at,error,previous_hash,record_hash)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                tuple(record[k] for k in (
                    "run_id","experiment_id","claim_id","manifest_digest","code_digest",
                    "dataset_digest","environment_digest","output_digest",
                    "expected_output_digest","status","executor_id","started_at",
                    "completed_at","error","previous_hash")) + (record_hash,))
        return {**record, "record_hash": record_hash}

    def get_run(self, run_id):
        row = self.db.execute("""SELECT run_id,experiment_id,claim_id,manifest_digest,
            code_digest,dataset_digest,environment_digest,output_digest,
            expected_output_digest,status,executor_id,started_at,completed_at,
            error,previous_hash,record_hash FROM reproduction_runs WHERE run_id=?""",
            (run_id,)).fetchone()
        if row is None:
            return None
        keys = ("run_id","experiment_id","claim_id","manifest_digest","code_digest",
            "dataset_digest","environment_digest","output_digest","expected_output_digest",
            "status","executor_id","started_at","completed_at","error","previous_hash",
            "record_hash")
        return dict(zip(keys, row))

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        rows = self.db.execute("""SELECT run_id,experiment_id,claim_id,manifest_digest,
            code_digest,dataset_digest,environment_digest,output_digest,
            expected_output_digest,status,executor_id,started_at,completed_at,error,
            previous_hash,record_hash FROM reproduction_runs ORDER BY rowid""")
        keys = ("run_id","experiment_id","claim_id","manifest_digest","code_digest",
            "dataset_digest","environment_digest","output_digest","expected_output_digest",
            "status","executor_id","started_at","completed_at","error","previous_hash")
        for row in rows:
            record = dict(zip(keys, row[:-1]))
            stored = row[-1]
            if record["previous_hash"] != previous or self._record_hash(record) != stored:
                return {"valid": False, "records_checked": checked,
                        "failed_record": record["run_id"]}
            previous, checked = stored, checked + 1
        return {"valid": True, "records_checked": checked, "head_hash": previous}

    def close(self):
        self.db.close()
