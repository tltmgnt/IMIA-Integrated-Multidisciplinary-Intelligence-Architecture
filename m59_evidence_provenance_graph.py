"""M59: persistent, cross-session scientific evidence provenance graph.

Nodes and directed relationships are immutable records. The graph describes
provenance; it does not authenticate identities, establish scientific truth, or
prove that a recorded experiment was independently executed.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path


NODE_KINDS = frozenset({
    "SESSION", "CLAIM", "EXPERIMENT", "ARTIFACT", "REVIEW",
    "DECISION", "VERIFIER", "DATASET", "HYPOTHESIS",
})
EDGE_KINDS = frozenset({
    "IN_SESSION", "GENERATED", "USED_INPUT", "SUPPORTS", "CHALLENGES",
    "REVIEWED", "DECIDED", "DEPENDS_ON", "REPRODUCES", "DERIVED_FROM",
})


class ProvenanceError(ValueError):
    """Invalid or inconsistent provenance graph operation."""


def _json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ProvenanceError("metadata must be finite JSON data") from exc


class EvidenceProvenanceGraph:
    """SQLite graph whose nodes and edges persist across research sessions.

    Edge direction is source -> target: the source is provenance for, or has
    the declared relationship to, the target. Cycles are rejected so lineage
    traversals have an unambiguous finite ancestry.
    """

    def __init__(self, path):
        self.path = str(Path(path))
        self._db = sqlite3.connect(self.path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS provenance_nodes (
                node_id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                session_id TEXT,
                metadata TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS provenance_edges (
                source_id TEXT NOT NULL REFERENCES provenance_nodes(node_id),
                target_id TEXT NOT NULL REFERENCES provenance_nodes(node_id),
                kind TEXT NOT NULL,
                metadata TEXT NOT NULL,
                PRIMARY KEY (source_id, target_id, kind),
                CHECK (source_id <> target_id)
            );
            CREATE INDEX IF NOT EXISTS provenance_edges_target
                ON provenance_edges(target_id);
            CREATE INDEX IF NOT EXISTS provenance_nodes_session
                ON provenance_nodes(session_id);
            CREATE TRIGGER IF NOT EXISTS provenance_nodes_no_update
            BEFORE UPDATE ON provenance_nodes BEGIN
                SELECT RAISE(ABORT, 'provenance nodes are immutable');
            END;
            CREATE TRIGGER IF NOT EXISTS provenance_nodes_no_delete
            BEFORE DELETE ON provenance_nodes BEGIN
                SELECT RAISE(ABORT, 'provenance nodes are immutable');
            END;
            CREATE TRIGGER IF NOT EXISTS provenance_edges_no_update
            BEFORE UPDATE ON provenance_edges BEGIN
                SELECT RAISE(ABORT, 'provenance edges are immutable');
            END;
            CREATE TRIGGER IF NOT EXISTS provenance_edges_no_delete
            BEFORE DELETE ON provenance_edges BEGIN
                SELECT RAISE(ABORT, 'provenance edges are immutable');
            END;
        """)
        self._db.commit()
        self.verify()

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def add_node(self, node_id, kind, *, session_id=None, metadata=None,
                 created_at=""):
        if not isinstance(node_id, str) or not node_id.strip():
            raise ProvenanceError("node_id must be a non-empty string")
        if kind not in NODE_KINDS:
            raise ProvenanceError("unsupported node kind")
        if session_id is not None and (
                not isinstance(session_id, str) or not session_id.strip()):
            raise ProvenanceError("session_id must be a non-empty string or None")
        if not isinstance(created_at, str):
            raise ProvenanceError("created_at must be a string")
        metadata_json = _json({} if metadata is None else metadata)
        with self._db:
            if session_id is not None:
                row = self._db.execute(
                    "SELECT kind FROM provenance_nodes WHERE node_id=?",
                    (session_id,),
                ).fetchone()
                if row is None or row[0] != "SESSION":
                    raise ProvenanceError("session_id must reference a registered SESSION")
            self._db.execute(
                "INSERT INTO provenance_nodes(node_id, kind, session_id, metadata, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (node_id, kind, session_id, metadata_json, created_at),
            )
        return node_id

    def add_edge(self, source_id, target_id, kind, *, metadata=None):
        if kind not in EDGE_KINDS:
            raise ProvenanceError("unsupported edge kind")
        metadata_json = _json({} if metadata is None else metadata)
        with self._db:
            ids = {row[0] for row in self._db.execute(
                "SELECT node_id FROM provenance_nodes WHERE node_id IN (?, ?)",
                (source_id, target_id),
            )}
            if source_id not in ids or target_id not in ids:
                raise ProvenanceError("both edge endpoints must exist")
            if source_id == target_id:
                raise ProvenanceError("self edges are not allowed")
            # Adding source -> target is cyclic iff target already reaches source.
            cycle = self._db.execute("""
                WITH RECURSIVE reachable(node_id) AS (
                    SELECT target_id FROM provenance_edges WHERE source_id = ?
                    UNION
                    SELECT e.target_id FROM provenance_edges e
                    JOIN reachable r ON e.source_id = r.node_id
                )
                SELECT 1 FROM reachable WHERE node_id = ? LIMIT 1
            """, (target_id, source_id)).fetchone()
            if cycle:
                raise ProvenanceError("edge would create a provenance cycle")
            self._db.execute(
                "INSERT INTO provenance_edges(source_id, target_id, kind, metadata) "
                "VALUES (?, ?, ?, ?)",
                (source_id, target_id, kind, metadata_json),
            )

    def node(self, node_id):
        row = self._db.execute(
            "SELECT node_id, kind, session_id, metadata, created_at "
            "FROM provenance_nodes WHERE node_id=?", (node_id,)
        ).fetchone()
        if row is None:
            raise KeyError(node_id)
        return {
            "id": row[0], "kind": row[1], "session_id": row[2],
            "metadata": json.loads(row[3]), "created_at": row[4],
        }

    def edges(self, node_id=None):
        if node_id is None:
            rows = self._db.execute(
                "SELECT source_id, target_id, kind, metadata "
                "FROM provenance_edges ORDER BY source_id, target_id, kind"
            ).fetchall()
        else:
            rows = self._db.execute(
                "SELECT source_id, target_id, kind, metadata FROM provenance_edges "
                "WHERE source_id=? OR target_id=? ORDER BY source_id, target_id, kind",
                (node_id, node_id),
            ).fetchall()
        return tuple({
            "source": r[0], "target": r[1], "kind": r[2],
            "metadata": json.loads(r[3]),
        } for r in rows)

    def lineage(self, node_id, direction="ancestors"):
        """Return transitive related nodes in deterministic breadth-first order."""
        if direction not in ("ancestors", "descendants"):
            raise ValueError("direction must be ancestors or descendants")
        self.node(node_id)  # fail clearly for an unknown root
        source_col, target_col = (
            ("target_id", "source_id") if direction == "ancestors"
            else ("source_id", "target_id")
        )
        seen, ordered, frontier = {node_id}, [], [node_id]
        while frontier:
            placeholders = ",".join("?" for _ in frontier)
            sql = (
                f"SELECT {target_col} FROM provenance_edges "
                f"WHERE {source_col} IN ({placeholders}) ORDER BY {target_col}"
            )
            following = []
            for (candidate,) in self._db.execute(sql, frontier).fetchall():
                if candidate not in seen:
                    seen.add(candidate)
                    ordered.append(candidate)
                    following.append(candidate)
            frontier = following
        return tuple(ordered)

    def session_nodes(self, session_id):
        row = self._db.execute(
            "SELECT kind FROM provenance_nodes WHERE node_id=?", (session_id,)
        ).fetchone()
        if row is None or row[0] != "SESSION":
            raise ProvenanceError("unknown session")
        return tuple(r[0] for r in self._db.execute(
            "SELECT node_id FROM provenance_nodes WHERE session_id=? "
            "ORDER BY node_id", (session_id,)
        ))

    def cross_session_links(self):
        """List edges connecting nodes assigned to different sessions."""
        rows = self._db.execute("""
            SELECT e.source_id, e.target_id, e.kind, s.session_id, t.session_id
            FROM provenance_edges e
            JOIN provenance_nodes s ON s.node_id=e.source_id
            JOIN provenance_nodes t ON t.node_id=e.target_id
            WHERE s.session_id IS NOT NULL AND t.session_id IS NOT NULL
              AND s.session_id <> t.session_id
            ORDER BY e.source_id, e.target_id, e.kind
        """).fetchall()
        return tuple({
            "source": r[0], "target": r[1], "kind": r[2],
            "source_session": r[3], "target_session": r[4],
        } for r in rows)

    def snapshot(self):
        """Return a deterministic JSON-compatible export of the current graph."""
        nodes = self._db.execute(
            "SELECT node_id FROM provenance_nodes ORDER BY node_id"
        ).fetchall()
        return {
            "nodes": [self.node(row[0]) for row in nodes],
            "edges": list(self.edges()),
        }

    def verify(self):
        """Check referential integrity, record encoding, allowed types and DAG shape."""
        violations = self._db.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise ProvenanceError("foreign-key integrity failure")
        for (kind, metadata) in self._db.execute(
                "SELECT kind, metadata FROM provenance_nodes"):
            if kind not in NODE_KINDS or _json(json.loads(metadata)) != metadata:
                raise ProvenanceError("invalid node record")
        for (kind, metadata) in self._db.execute(
                "SELECT kind, metadata FROM provenance_edges"):
            if kind not in EDGE_KINDS or _json(json.loads(metadata)) != metadata:
                raise ProvenanceError("invalid edge record")
        # Kahn's algorithm establishes acyclicity independently of insertion API.
        rows = self._db.execute(
            "SELECT node_id FROM provenance_nodes"
        ).fetchall()
        indegree = {row[0]: 0 for row in rows}
        adjacency = {node_id: [] for node_id in indegree}
        for source, target in self._db.execute(
                "SELECT source_id, target_id FROM provenance_edges"):
            if source not in adjacency or target not in indegree:
                raise ProvenanceError("edge endpoint missing")
            adjacency[source].append(target)
            indegree[target] += 1
        queue = [node for node, degree in indegree.items() if degree == 0]
        visited = 0
        while queue:
            current = queue.pop()
            visited += 1
            for target in adjacency[current]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    queue.append(target)
        if visited != len(indegree):
            raise ProvenanceError("provenance graph contains a cycle")
        return True
