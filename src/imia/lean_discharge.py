"""Local Lean execution evidence for regenerated identity obligations.

Trust boundary: the configured Lean executable and local database are trusted.
A successful exit is not an independently authenticated proof attestation.
"""
import json
import sqlite3
import subprocess
import tempfile
from pathlib import Path

from imia.bounded_discovery import digest
from imia.lean_identity import validate_export


def execute(certificate, artifact, database, *, lean="lean", timeout=30):
    """Run only regenerated source; record every outcome, including failures."""
    if not validate_export(certificate, artifact):
        raise ValueError("artifact does not match certificate")
    if not 0 < timeout <= 300:
        raise ValueError("timeout must be in (0, 300]")
    source = artifact["payload"]["source"]
    version = ""
    status = "ERROR"
    output = ""
    try:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Identity.lean"
            path.write_text(source, encoding="utf-8")
            v = subprocess.run([lean, "--version"], capture_output=True,
                               text=True, timeout=timeout, check=False)
            version = (v.stdout + v.stderr)[:4096]
            if v.returncode != 0:
                raise RuntimeError("Lean version query failed")
            run = subprocess.run([lean, str(path)], capture_output=True,
                                 text=True, timeout=timeout, check=False)
            output = (run.stdout + run.stderr)[:16384]
            status = "CHECKED" if run.returncode == 0 else "FAILED"
    except subprocess.TimeoutExpired:
        status = "TIMEOUT"
    except (OSError, RuntimeError) as exc:
        output = str(exc)[:4096]
    payload = {"schema": "imia.lean-execution.v1",
               "certificate_sha256": certificate["sha256"],
               "artifact_sha256": artifact["sha256"],
               "toolchain_version": version, "status": status,
               "output": output, "scope": "coefficient_list_equality",
               "millennium_solution": False}
    evidence = {"payload": payload, "sha256": digest(payload)}
    with sqlite3.connect(database) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS lean_runs "
                   "(id INTEGER PRIMARY KEY, certificate TEXT NOT NULL, evidence TEXT NOT NULL)")
        db.execute("INSERT INTO lean_runs(certificate, evidence) VALUES (?, ?)",
                   (certificate["sha256"], json.dumps(evidence, sort_keys=True)))
        from imia.automatic_invalidation import invalidate
        invalidate(db, certificate["sha256"], evidence["sha256"])
    return evidence


def history(database, certificate):
    """Read recorded executions for this certificate, checking record integrity."""
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE IF NOT EXISTS lean_runs "
                   "(id INTEGER PRIMARY KEY, certificate TEXT NOT NULL, evidence TEXT NOT NULL)")
        rows = db.execute("SELECT evidence FROM lean_runs WHERE certificate=? ORDER BY id",
                          (certificate["sha256"],)).fetchall()
    result = []
    for (raw,) in rows:
        item = json.loads(raw)
        if (item["sha256"] != digest(item["payload"]) or
                item["payload"]["certificate_sha256"] != certificate["sha256"]):
            raise ValueError("corrupt execution record")
        result.append(item)
    return result
