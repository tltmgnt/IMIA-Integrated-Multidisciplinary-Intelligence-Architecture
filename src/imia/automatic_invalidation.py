"""Invalidate discharged obligations in the same transaction as execution recording.

Dependencies are opt-in; older review registries are not controlled by this module.
"""
import sqlite3
from imia.transactional_discharge import _schema, _event


def _deps(db):
    db.execute("CREATE TABLE IF NOT EXISTS formal_dependencies (parent TEXT NOT NULL, child TEXT NOT NULL, PRIMARY KEY(parent,child))")


def add_dependency(database, parent, child):
    """Child depends on parent. Require existing nodes; prohibit cycles."""
    with sqlite3.connect(database) as db:
        db.execute("BEGIN IMMEDIATE")
        _schema(db)
        _deps(db)
        for key in (parent, child):
            if not db.execute("SELECT 1 FROM formal_obligations WHERE id=?", (key,)).fetchone():
                raise ValueError("unknown obligation")
        if parent == child:
            raise ValueError("dependency cycle")
        descendants = _descendants(db, child)
        if parent in descendants:
            raise ValueError("dependency cycle")
        if db.execute("SELECT state FROM formal_obligations WHERE id=?", (child,)).fetchone()[0] == "DISCHARGED":
            raise ValueError("reopen child before adding dependency")
        db.execute("INSERT OR IGNORE INTO formal_dependencies VALUES (?,?)", (parent, child))


def _descendants(db, root):
    seen, todo = set(), [root]
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        todo.extend(row[0] for row in db.execute("SELECT child FROM formal_dependencies WHERE parent=?", (key,)))
    return seen


def invalidate(db, certificate, new_evidence):
    """Called inside the execution writer's transaction after inserting a run."""
    _schema(db)
    _deps(db)
    import json
    rows = db.execute("SELECT evidence FROM lean_runs WHERE certificate=? ORDER BY id", (certificate,)).fetchall()
    old = {json.loads(row[0])["sha256"] for row in rows}
    old.discard(new_evidence)
    roots = [key for key, evidence in db.execute("SELECT id,evidence FROM formal_obligations WHERE state='DISCHARGED'") if evidence in old]
    affected = set()
    for root in roots:
        affected.update(_descendants(db, root))
    for key in sorted(affected):
        row = db.execute("SELECT state FROM formal_obligations WHERE id=?", (key,)).fetchone()
        if row and row[0] == "DISCHARGED":
            _event(db, key, "REOPENED", None)
    return sorted(affected)
