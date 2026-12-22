"""Scoped universal polynomial discharge in the formal obligation registry.

Local Lean execution and database are trusted. Reconcile in the same transaction
as the review; never use coefficient-only evidence for this obligation.
"""
import json
import sqlite3

from imia.bounded_discovery import digest
from imia.lean_generalization import validate_export
from imia.generalization_execution import SCOPE
from imia.transactional_discharge import _schema, _event
from imia.dependency_assurance import dependency_report


def _latest(db, certificate, artifact):
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='generalization_runs'").fetchone()
    if not exists:
        return None
    row = db.execute("SELECT evidence FROM generalization_runs WHERE certificate=? ORDER BY id DESC LIMIT 1",
                     (certificate["sha256"],)).fetchone()
    if not row:
        return None
    item = json.loads(row[0])
    p = item["payload"]
    if (item["sha256"] != digest(p) or p["schema"] != "imia.generalization-execution.v1"
            or p["certificate_sha256"] != certificate["sha256"]
            or p["artifact_sha256"] != artifact["sha256"]
            or p["scope"] != SCOPE or p["status"] != "CHECKED"
            or not p["toolchain_version"]):
        return None
    return item["sha256"]


def transition(database, certificate, artifact, *, reviewer=None, evidence=None):
    if not validate_export(certificate, artifact):
        raise ValueError("artifact does not match certificate")
    key = "generalization:" + certificate["sha256"] + ":" + artifact["sha256"]
    with sqlite3.connect(database) as db:
        db.execute("BEGIN IMMEDIATE")
        _schema(db)
        current = _latest(db, certificate, artifact)
        row = db.execute("SELECT state,evidence FROM formal_obligations WHERE id=?", (key,)).fetchone()
        if row is None:
            _event(db, key, "OPEN", None)
            row = ("OPEN", None)
        deps = dependency_report(db, key)
        if row[0] == "DISCHARGED" and (row[1] != current or not deps["eligible"]):
            _event(db, key, "REOPENED", None)
            row = ("REOPENED", None)
        if reviewer is not None:
            if not isinstance(reviewer, str) or not reviewer.strip() or not current or evidence != current:
                raise ValueError("reviewer and latest matching successful execution required")
            if not deps["eligible"]:
                raise ValueError("undischarged dependency")
            if row != ("DISCHARGED", current):
                _event(db, key, "DISCHARGED", current)
                payload = {"reviewer": reviewer, "evidence": current}
                db.execute("INSERT INTO formal_events(obligation,payload,sha256) VALUES (?,?,?)",
                           (key, json.dumps(payload, sort_keys=True), digest(payload)))
            row = ("DISCHARGED", current)
        return {"id": key, "state": row[0], "execution_sha256": current,
                "scope": SCOPE, "millennium_solution": False}


def invalidate(db, certificate_sha256):
    """Called inside the execution writer transaction; reopen all descendants."""
    from imia.automatic_invalidation import _descendants
    _schema(db)
    prefix = "generalization:" + certificate_sha256 + ":"
    roots = [key for (key,) in db.execute(
        "SELECT id FROM formal_obligations WHERE state='DISCHARGED'").fetchall()
        if key.startswith(prefix)]
    affected = set()
    for root in roots:
        affected.update(_descendants(db, root))
    for key in sorted(affected):
        row = db.execute("SELECT state FROM formal_obligations WHERE id=?", (key,)).fetchone()
        if row and row[0] == "DISCHARGED":
            _event(db, key, "REOPENED", None)
    return sorted(affected)
