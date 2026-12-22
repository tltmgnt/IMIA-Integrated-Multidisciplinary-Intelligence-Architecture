"""Local persistent temporal registry for IMIA workflow artifacts.

SQLite snapshot transactions; no authenticated approvals or background worker.
"""
import json
import sqlite3
from .integration_acceptance import check_audit, digest
from .dependency_gate import assess


class TemporalRegistry:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS versions (
            node TEXT NOT NULL, version INTEGER NOT NULL, artifact TEXT NOT NULL,
            dependencies TEXT NOT NULL, PRIMARY KEY(node, version));
        CREATE TABLE IF NOT EXISTS heads (
            node TEXT PRIMARY KEY, version INTEGER NOT NULL,
            review TEXT NOT NULL, stale INTEGER NOT NULL,
            FOREIGN KEY(node,version) REFERENCES versions(node,version));
        CREATE TABLE IF NOT EXISTS events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
            node TEXT NOT NULL, detail TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')));
        """)
        self.db.commit()

    def close(self):
        self.db.close()

    def _event(self, kind, node, detail):
        self.db.execute("INSERT INTO events(kind,node,detail) VALUES(?,?,?)",
                        (kind, node, json.dumps(detail, sort_keys=True)))

    def _snapshot(self):
        rows = self.db.execute("""SELECT h.node,h.version,h.review,h.stale,
            v.artifact,v.dependencies FROM heads h JOIN versions v
            ON h.node=v.node AND h.version=v.version""").fetchall()
        return {n: {"version": v, "review": r, "stale": bool(s),
                    "artifact": json.loads(a), "dependencies": json.loads(d)}
                for n,v,r,s,a,d in rows}

    def snapshot(self):
        with self.db:
            self.db.execute("BEGIN")
            return self._snapshot()

    def _invalidate(self, node, snapshot):
        # Traverse reverse dependencies, including already-stale nodes.
        affected = set()
        frontier = [node]
        while frontier:
            parent = frontier.pop()
            for child, entry in snapshot.items():
                if parent in entry["dependencies"] and child != node and child not in affected:
                    affected.add(child)
                    frontier.append(child)
        for child in sorted(affected):
            self.db.execute("UPDATE heads SET stale=1, review='pending' WHERE node=?", (child,))
            self._event("INVALIDATED", child, {"upstream": node})
        return sorted(affected)

    def put(self, node, artifact, dependencies):
        if not isinstance(node, str) or not node or not check_audit(artifact):
            raise ValueError("valid node and internally consistent artifact required")
        if not isinstance(dependencies, dict) or any(
            not isinstance(k, str) or not k or not isinstance(v, str)
            for k,v in dependencies.items()):
            raise ValueError("dependencies must map node IDs to artifact digests")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            snapshot = self._snapshot()
            if node in dependencies:
                raise ValueError("self dependency")
            for dep, pin in dependencies.items():
                if dep not in snapshot or digest(snapshot[dep]["artifact"]) != pin:
                    raise ValueError("missing or mismatched dependency: " + dep)
            # Reject cycles introduced by replacing an existing node.
            def reaches(start, target, seen):
                if start == target:
                    return True
                if start in seen:
                    return False
                seen.add(start)
                return any(reaches(d, target, seen) for d in snapshot[start]["dependencies"])
            if any(reaches(dep, node, set()) for dep in dependencies):
                raise ValueError("dependency cycle")
            version = snapshot.get(node, {}).get("version", 0) + 1
            self.db.execute("INSERT INTO versions VALUES(?,?,?,?)",
                            (node, version, json.dumps(artifact, sort_keys=True),
                             json.dumps(dependencies, sort_keys=True)))
            self.db.execute("""INSERT INTO heads VALUES(?,?,'pending',0)
                ON CONFLICT(node) DO UPDATE SET version=excluded.version,
                review='pending',stale=0""", (node, version))
            self._event("VERSION_REGISTERED", node, {"version": version, "digest": digest(artifact)})
            affected = self._invalidate(node, snapshot)
            return {"version": version, "invalidated": affected}

    def review(self, node, approved):
        if type(approved) is not bool:
            raise ValueError("approved must be boolean")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            snapshot = self._snapshot()
            if node not in snapshot:
                raise ValueError("unknown node")
            if approved:
                # Check the entire closure with the target provisionally approved.
                if snapshot[node]["stale"] or any(v["stale"] for k,v in snapshot.items()
                    if k in self._closure(snapshot, node)):
                    raise ValueError("stale dependency requires a new version")
                snapshot[node]["review"] = "approved"
                if assess(snapshot, node)["status"] != "ELIGIBLE_FOR_HUMAN_REVIEW":
                    raise ValueError("dependency gate blocked")
            self.db.execute("UPDATE heads SET review=? WHERE node=?",
                            ("approved" if approved else "pending", node))
            self._event("REVIEW_RECORDED", node, {"approved": approved,
                        "version": snapshot[node]["version"]})
            if not approved:
                self._invalidate(node, snapshot)

    @staticmethod
    def _closure(snapshot, node):
        seen = set()
        pending = [node]
        while pending:
            n = pending.pop()
            if n in seen or n not in snapshot:
                continue
            seen.add(n)
            pending.extend(snapshot[n]["dependencies"])
        return seen

    def evaluate(self, node):
        snapshot = self.snapshot()
        result = assess(snapshot, node)
        stale = sorted(n for n in self._closure(snapshot, node) if snapshot[n]["stale"])
        if stale:
            result["status"] = "BLOCKED"
            result["errors"].append("stale nodes: " + ", ".join(stale))
        return result

    def events(self):
        return [{"seq": s, "kind": k, "node": n, "detail": json.loads(d), "created_at": t}
                for s,k,n,d,t in self.db.execute(
                    "SELECT seq,kind,node,detail,created_at FROM events ORDER BY seq")]
