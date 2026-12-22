"""Execute regenerated universal polynomial obligations with local Lean.

The executable and local storage are trusted; records are not signed attestations.
"""
import json
import sqlite3
import subprocess
import tempfile
from pathlib import Path

from imia.bounded_discovery import digest
from imia.lean_generalization import validate_export

SCOPE = "integer_horner_evaluation_all_integers"


def execute(certificate, artifact, database, *, lean="lean", timeout=30):
    if not validate_export(certificate, artifact):
        raise ValueError("artifact does not match certificate")
    if not 0 < timeout <= 300:
        raise ValueError("timeout must be in (0, 300]")
    status, version, output = "ERROR", "", ""
    try:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Generalization.lean"
            path.write_text(artifact["payload"]["source"], encoding="utf-8")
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
    payload = {"schema": "imia.generalization-execution.v1",
               "certificate_sha256": certificate["sha256"],
               "artifact_sha256": artifact["sha256"], "scope": SCOPE,
               "toolchain_version": version, "status": status,
               "output": output, "millennium_solution": False}
    evidence = {"payload": payload, "sha256": digest(payload)}
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE IF NOT EXISTS generalization_runs "
                   "(id INTEGER PRIMARY KEY, certificate TEXT NOT NULL, evidence TEXT NOT NULL)")
        db.execute("INSERT INTO generalization_runs(certificate,evidence) VALUES (?,?)",
                   (certificate["sha256"], json.dumps(evidence, sort_keys=True)))
        from imia.transactional_generalization import invalidate
        invalidate(db, certificate["sha256"])
    return evidence


def history(database, certificate):
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE IF NOT EXISTS generalization_runs "
                   "(id INTEGER PRIMARY KEY, certificate TEXT NOT NULL, evidence TEXT NOT NULL)")
        rows = db.execute("SELECT evidence FROM generalization_runs WHERE certificate=? ORDER BY id",
                          (certificate["sha256"],)).fetchall()
    result = []
    for (raw,) in rows:
        item = json.loads(raw)
        if (item["sha256"] != digest(item["payload"]) or
                item["payload"]["certificate_sha256"] != certificate["sha256"]):
            raise ValueError("corrupt execution record")
        result.append(item)
    return result


def acceptance(database, certificate, artifact):
    """Return latest execution status, never treating export alone as proof."""
    if not validate_export(certificate, artifact):
        raise ValueError("artifact does not match certificate")
    runs = history(database, certificate)
    latest = runs[-1]["payload"] if runs else None
    accepted = bool(latest and latest["schema"] == "imia.generalization-execution.v1"
                    and latest["scope"] == SCOPE
                    and latest["artifact_sha256"] == artifact["sha256"]
                    and latest["status"] == "CHECKED"
                    and latest["toolchain_version"])
    return {"accepted": accepted, "scope": SCOPE,
            "evidence_sha256": runs[-1]["sha256"] if runs else None,
            "millennium_solution": False}
