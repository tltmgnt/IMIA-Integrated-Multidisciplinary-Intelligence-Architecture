"""Transactional lifecycle for bounded formal obligations.

Use this registry exclusively for discharge. Local execution and DB are trusted.
Reconciliation is performed on access, not by a background process.
"""
import json
import sqlite3

from imia.bounded_discovery import digest
from imia.formal_review import assess


def _schema(db):
    db.execute("CREATE TABLE IF NOT EXISTS formal_obligations (id TEXT PRIMARY KEY, state TEXT NOT NULL, evidence TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS formal_events (id INTEGER PRIMARY KEY, obligation TEXT NOT NULL, payload TEXT NOT NULL, sha256 TEXT NOT NULL)")


def _event(db, key, state, evidence):
    payload = {"obligation": key, "state": state, "evidence": evidence}
    db.execute("INSERT INTO formal_events(obligation,payload,sha256) VALUES (?,?,?)",
               (key, json.dumps(payload, sort_keys=True), digest(payload)))
    db.execute("INSERT OR REPLACE INTO formal_obligations VALUES (?,?,?)",
               (key, state, evidence))


def _latest(db, certificate, artifact):
    rows = db.execute("SELECT evidence FROM lean_runs WHERE certificate=? ORDER BY id DESC LIMIT 1",
                      (certificate["sha256"],)).fetchall()
    if not rows:
        return None
    item = json.loads(rows[0][0])
    p = item["payload"]
    if (item["sha256"] != digest(p) or p["certificate_sha256"] != certificate["sha256"]
            or p["artifact_sha256"] != artifact["sha256"] or p["status"] != "CHECKED"):
        return None
    return item["sha256"]


def transition(database, report, certificate, artifact, *, reviewer=None, evidence=None):
    """Reconcile on read; discharge only with a reviewer and latest matching evidence.

    All lifecycle writes and the latest execution check share a SQLite write lock.
    An omitted reviewer performs reconciliation only.
    """
    result = assess(report, certificate, artifact, database)
    key = result["handoff_sha256"] + ":" + artifact["sha256"]
    with sqlite3.connect(database) as db:
        db.execute("BEGIN IMMEDIATE")
        _schema(db)
        current = _latest(db, certificate, artifact)
        row = db.execute("SELECT state,evidence FROM formal_obligations WHERE id=?", (key,)).fetchone()
        if row is None:
            _event(db, key, "OPEN", None)
            row = ("OPEN", None)
        if row[0] == "DISCHARGED" and row[1] != current:
            _event(db, key, "REOPENED", current)
            row = ("REOPENED", current)
        if reviewer is not None:
            from imia.automatic_invalidation import _deps
            _deps(db)
            blocked = db.execute("SELECT d.parent FROM formal_dependencies d LEFT JOIN formal_obligations p ON p.id=d.parent WHERE d.child=? AND (p.state IS NULL OR p.state != 'DISCHARGED')", (key,)).fetchall()
            if blocked:
                raise ValueError("undischarged dependency")
            if not isinstance(reviewer, str) or not reviewer.strip() or not current or evidence != current:
                raise ValueError("reviewer and latest matching successful execution required")
            if row != ("DISCHARGED", current):
                _event(db, key, "DISCHARGED", current)
            db.execute("INSERT INTO formal_events(obligation,payload,sha256) VALUES (?,?,?)",
                       (key, json.dumps({"reviewer": reviewer, "evidence": current}, sort_keys=True),
                        digest({"reviewer": reviewer, "evidence": current})))
        return {"id": key, "state": "DISCHARGED" if reviewer is not None else row[0],
                "execution_sha256": current, "scope": "coefficient_list_equality",
                "millennium_solution": False}


def history(database, key):
    """Return integrity-checked lifecycle events in insertion order."""
    with sqlite3.connect(database) as db:
        _schema(db)
        rows = db.execute("SELECT payload,sha256 FROM formal_events WHERE obligation=? ORDER BY id", (key,)).fetchall()
    events = []
    for raw, sha in rows:
        payload = json.loads(raw)
        if digest(payload) != sha:
            raise ValueError("corrupt lifecycle event")
        events.append(payload)
    return events
