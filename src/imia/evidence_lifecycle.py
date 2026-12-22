"""Persistent evidence lifecycle with evaluation-time expiry and revalidation queue.

Local SQLite metadata only; reviewer allowlists are not authentication.
"""
import json
from .evidence_registry import assess_evidence
from .integration_acceptance import digest


class EvidenceLifecycle:
    def __init__(self, registry, authorized_reviewers):
        self.registry = registry
        self.db = registry.db
        self.reviewers = frozenset(authorized_reviewers)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS evidence_versions (
            node TEXT NOT NULL, version INTEGER NOT NULL, revision INTEGER NOT NULL,
            manifest TEXT NOT NULL, PRIMARY KEY(node,version,revision));
        CREATE TABLE IF NOT EXISTS evidence_assessments (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, node TEXT NOT NULL,
            version INTEGER NOT NULL, revision INTEGER NOT NULL,
            evaluated_at TEXT NOT NULL, report TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS evidence_queue (
            node TEXT PRIMARY KEY, reason TEXT NOT NULL);
        """)
        self.db.commit()

    def _latest(self, node, version):
        row = self.db.execute("""SELECT revision,manifest FROM evidence_versions
            WHERE node=? AND version=? ORDER BY revision DESC LIMIT 1""",
            (node, version)).fetchone()
        return (row[0], json.loads(row[1])) if row else (0, None)

    def _queue(self, node, reason):
        self.db.execute("""INSERT INTO evidence_queue VALUES(?,?)
            ON CONFLICT(node) DO UPDATE SET reason=excluded.reason""", (node, reason))

    def _invalidate(self, node, snapshot, reason):
        # Evidence changes invalidate the root as well as its descendants.
        self.db.execute("UPDATE heads SET stale=1,review='pending' WHERE node=?", (node,))
        affected = self.registry._invalidate(node, snapshot)
        for n in [node] + affected:
            self._queue(n, reason)
        self.registry._event("EVIDENCE_INVALIDATED", node,
                             {"reason": reason, "affected": affected})

    def register(self, node, manifest):
        """Append a manifest revision for the current artifact version.

        A replacement requires revalidation even if its content is identical.
        """
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be an object")
        encoded = json.dumps(manifest, sort_keys=True, allow_nan=False)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            snapshot = self.registry._snapshot()
            if node not in snapshot:
                raise ValueError("unknown node")
            entry = snapshot[node]
            version = entry["version"]
            revision, _ = self._latest(node, version)
            revision += 1
            self.db.execute("INSERT INTO evidence_versions VALUES(?,?,?,?)",
                            (node, version, revision, encoded))
            if revision > 1:
                self._invalidate(node, snapshot, "evidence revision changed")
            else:
                self.db.execute("UPDATE heads SET review='pending' WHERE node=?", (node,))
                self.registry._invalidate(node, snapshot)
                self._queue(node, "initial evidence requires review")
            self.registry._event("EVIDENCE_REGISTERED", node,
                                 {"version": version, "revision": revision,
                                  "manifest_digest": digest(manifest)})
            return revision

    def evaluate(self, node, *, now):
        """Assess current evidence and invalidate on failure in one transaction.

        This does not approve a claim or clear stale flags. A new artifact
        version and explicit review are required to restore registry eligibility.
        """
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            snapshot = self.registry._snapshot()
            if node not in snapshot:
                raise ValueError("unknown node")
            entry = snapshot[node]
            revision, manifest = self._latest(node, entry["version"])
            report = assess_evidence(manifest, entry["artifact"], entry["version"],
                                     now=now, authorized_reviewers=self.reviewers)
            self.db.execute("""INSERT INTO evidence_assessments
                (node,version,revision,evaluated_at,report) VALUES(?,?,?,?,?)""",
                (node, entry["version"], revision, str(now), json.dumps(report, sort_keys=True)))
            if report["status"] != "METADATA_REQUIREMENTS_MET":
                self._invalidate(node, snapshot, "evidence assessment blocked")
            return {"node": node, "version": entry["version"], "revision": revision,
                    "assessment": report, "scientific_validation": False}

    def queue(self):
        return [{"node": n, "reason": r} for n,r in self.db.execute(
            "SELECT node,reason FROM evidence_queue ORDER BY node")]

    def history(self, node):
        return [{"sequence": s, "version": v, "revision": r, "evaluated_at": t,
                 "report": json.loads(p)} for s,v,r,t,p in self.db.execute(
            """SELECT seq,version,revision,evaluated_at,report FROM evidence_assessments
               WHERE node=? ORDER BY seq""", (node,))]
