"""Versioned scientific knowledge graph and governed claim-state transitions.

Edges point from prerequisite/source nodes to dependent nodes. Evidence changes
mark downstream claims stale; they do not assert that those claims are false.
VALIDATED and REJECTED transitions require an injected governance callback.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone


class KnowledgeStateError(ValueError):
    """Invalid graph, transition, snapshot, or governance receipt."""


NODE_TYPES = {"CLAIM", "HYPOTHESIS", "EVIDENCE", "EXPERIMENT"}
CLAIM_STATES = {"PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
                "VALIDATED", "STALE", "REJECTED"}
TRANSITIONS = {
    "PROPOSED": {"UNDER_REVIEW", "STALE"},
    "UNDER_REVIEW": {"SUPPORTED", "REPRODUCED", "STALE", "REJECTED"},
    "SUPPORTED": {"UNDER_REVIEW", "REPRODUCED", "STALE", "REJECTED"},
    "REPRODUCED": {"UNDER_REVIEW", "VALIDATED", "STALE", "REJECTED"},
    "VALIDATED": {"UNDER_REVIEW", "STALE"},
    "STALE": {"UNDER_REVIEW", "REJECTED"},
    "REJECTED": {"UNDER_REVIEW"},
}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False)
    except (TypeError, ValueError):
        raise KnowledgeStateError("data must be finite JSON-compatible values")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class KnowledgeStateEngine:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:", governance_callback=None):
        if governance_callback is not None and not callable(governance_callback):
            raise KnowledgeStateError("governance_callback must be callable")
        self.authorize = governance_callback
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS knowledge_nodes(
            node_id TEXT PRIMARY KEY, node_type TEXT NOT NULL,
            payload_json TEXT NOT NULL, version INTEGER NOT NULL,
            created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS knowledge_edges(
            source_id TEXT NOT NULL, dependent_id TEXT NOT NULL,
            relation TEXT NOT NULL, created_at TEXT NOT NULL,
            PRIMARY KEY(source_id,dependent_id,relation),
            FOREIGN KEY(source_id) REFERENCES knowledge_nodes(node_id),
            FOREIGN KEY(dependent_id) REFERENCES knowledge_nodes(node_id));
        CREATE TABLE IF NOT EXISTS claim_heads(
            claim_id TEXT PRIMARY KEY, state TEXT NOT NULL,
            version INTEGER NOT NULL, stale INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(claim_id) REFERENCES knowledge_nodes(node_id));
        CREATE TABLE IF NOT EXISTS state_events(
            seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL,
            event_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
            record_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS knowledge_snapshots(
            snapshot_id TEXT PRIMARY KEY, snapshot_json TEXT NOT NULL,
            snapshot_digest TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS state_events_no_update
        BEFORE UPDATE ON state_events BEGIN
            SELECT RAISE(ABORT,'state event ledger is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS state_events_no_delete
        BEFORE DELETE ON state_events BEGIN
            SELECT RAISE(ABORT,'state event ledger is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS snapshots_no_update
        BEFORE UPDATE ON knowledge_snapshots BEGIN
            SELECT RAISE(ABORT,'snapshots are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS snapshots_no_delete
        BEFORE DELETE ON knowledge_snapshots BEGIN
            SELECT RAISE(ABORT,'snapshots are append-only');
        END;
        """)
        self.db.commit()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise KnowledgeStateError(field + " must be non-empty text")
        return value.strip()

    def close(self):
        self.db.close()

    def _append_event(self, event):
        row = self.db.execute(
            "SELECT record_hash FROM state_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        previous = row[0] if row else self.GENESIS
        body = dict(event, previous_hash=previous)
        record_hash = _digest(body)
        self.db.execute("INSERT INTO state_events(event_id,event_json,previous_hash,record_hash) VALUES(?,?,?,?)",
                        (event["event_id"], _canonical(event), previous, record_hash))
        return record_hash

    def register_node(self, node_id, node_type, payload=None):
        node_id = self._text(node_id, "node_id")
        if node_type not in NODE_TYPES:
            raise KnowledgeStateError("unsupported node_type")
        payload = {} if payload is None else payload
        if not isinstance(payload, dict):
            raise KnowledgeStateError("payload must be an object")
        encoded = _canonical(payload)
        now = datetime.now(timezone.utc).isoformat()
        with self.db:
            if self.db.execute("SELECT 1 FROM knowledge_nodes WHERE node_id=?", (node_id,)).fetchone():
                raise KnowledgeStateError("node already exists; node records are versioned, not overwritten")
            self.db.execute("INSERT INTO knowledge_nodes VALUES(?,?,?,?,?)",
                            (node_id,node_type,encoded,1,now))
            if node_type == "CLAIM":
                self.db.execute("INSERT INTO claim_heads(claim_id,state,version,stale) VALUES(?,?,?,0)",
                                (node_id,"PROPOSED",1))
            self._append_event({"event_id":str(uuid.uuid4()),"kind":"NODE_REGISTERED",
                                "node_id":node_id,"node_type":node_type,
                                "node_version":1,"payload_digest":_digest(payload),
                                "created_at":now})
        return {"node_id":node_id,"node_type":node_type,"version":1}

    def add_dependency(self, source_id, dependent_id, relation="DEPENDS_ON"):
        source_id = self._text(source_id,"source_id")
        dependent_id = self._text(dependent_id,"dependent_id")
        relation = self._text(relation,"relation")
        if source_id == dependent_id:
            raise KnowledgeStateError("self dependency is not allowed")
        with self.db:
            exists = self.db.execute("SELECT COUNT(*) FROM knowledge_nodes WHERE node_id IN (?,?)",
                                     (source_id,dependent_id)).fetchone()[0]
            if exists != 2:
                raise KnowledgeStateError("both dependency nodes must be registered")
            # Adding source -> dependent is cyclic if dependent already reaches source.
            todo, seen = [dependent_id], set()
            while todo:
                current = todo.pop()
                if current == source_id:
                    raise KnowledgeStateError("dependency cycle rejected")
                if current in seen:
                    continue
                seen.add(current)
                todo.extend(x[0] for x in self.db.execute(
                    "SELECT dependent_id FROM knowledge_edges WHERE source_id=?", (current,)))
            self.db.execute("INSERT INTO knowledge_edges VALUES(?,?,?,?)",
                            (source_id,dependent_id,relation,datetime.now(timezone.utc).isoformat()))
            self._append_event({"event_id":str(uuid.uuid4()),"kind":"DEPENDENCY_ADDED",
                                "source_id":source_id,"dependent_id":dependent_id,
                                "relation":relation,"created_at":datetime.now(timezone.utc).isoformat()})
        return {"source_id":source_id,"dependent_id":dependent_id,"relation":relation}

    def _downstream_claims(self, changed_node):
        todo, seen, claims = [changed_node], set(), set()
        while todo:
            current = todo.pop()
            if current in seen:
                continue
            seen.add(current)
            for (child,) in self.db.execute(
                "SELECT dependent_id FROM knowledge_edges WHERE source_id=?", (current,)):
                row = self.db.execute("SELECT node_type FROM knowledge_nodes WHERE node_id=?",
                                      (child,)).fetchone()
                if row and row[0] == "CLAIM":
                    claims.add(child)
                todo.append(child)
        return sorted(claims)

    def record_evidence_change(self, evidence_id, change_digest, reason):
        evidence_id = self._text(evidence_id,"evidence_id")
        reason = self._text(reason,"reason")
        if not isinstance(change_digest,str) or len(change_digest)!=64 or any(
            c not in "0123456789abcdef" for c in change_digest):
            raise KnowledgeStateError("change_digest must be lowercase SHA-256 hex")
        row = self.db.execute("SELECT node_type FROM knowledge_nodes WHERE node_id=?",
                              (evidence_id,)).fetchone()
        if not row or row[0] != "EVIDENCE":
            raise KnowledgeStateError("evidence_id must identify a registered EVIDENCE node")
        affected = self._downstream_claims(evidence_id)
        now = datetime.now(timezone.utc).isoformat()
        with self.db:
            for claim in affected:
                self.db.execute("UPDATE claim_heads SET state='STALE',stale=1,version=version+1 WHERE claim_id=?",
                                (claim,))
            event = {"event_id":str(uuid.uuid4()),"kind":"EVIDENCE_CHANGE_PROPAGATED",
                     "evidence_id":evidence_id,"change_digest":change_digest,
                     "reason":reason,"affected_claims":affected,"created_at":now,
                     "automatic_scientific_rejection":False}
            self._append_event(event)
        return event

    def transition_claim(self, claim_id, target_state, *, actor, rationale,
                         governance_receipt=None):
        claim_id = self._text(claim_id,"claim_id")
        actor = self._text(actor,"actor")
        rationale = self._text(rationale,"rationale")
        if target_state not in CLAIM_STATES:
            raise KnowledgeStateError("unsupported target claim state")
        row = self.db.execute("SELECT state,version,stale FROM claim_heads WHERE claim_id=?",
                              (claim_id,)).fetchone()
        if row is None:
            raise KnowledgeStateError("unknown claim")
        current, version, stale = row
        if target_state not in TRANSITIONS[current]:
            raise KnowledgeStateError("transition not allowed: %s -> %s" % (current,target_state))
        if target_state in {"VALIDATED","REJECTED"}:
            if self.authorize is None:
                raise PermissionError("VALIDATED/REJECTED require an injected governance callback")
            request = {"claim_id":claim_id,"from_state":current,"to_state":target_state,
                       "expected_version":version,"actor":actor,"rationale":rationale}
            receipt = self.authorize(request, governance_receipt)
            if not isinstance(receipt,dict) or receipt.get("status")!="ACCEPTED" or not receipt.get("receipt_id"):
                raise PermissionError("governance callback did not return an accepted receipt")
            if receipt.get("claim_id") not in (None,claim_id) or receipt.get("to_state") not in (None,target_state):
                raise PermissionError("governance receipt does not match requested transition")
        else:
            receipt = None
        if target_state == "VALIDATED" and (stale or current != "REPRODUCED"):
            raise KnowledgeStateError("claim must be current and REPRODUCED before VALIDATED")
        now = datetime.now(timezone.utc).isoformat()
        event = {"event_id":str(uuid.uuid4()),"kind":"CLAIM_STATE_TRANSITION",
                 "claim_id":claim_id,"from_state":current,"to_state":target_state,
                 "from_version":version,"to_version":version+1,"actor":actor,
                 "rationale":rationale,"governance_receipt":receipt,"created_at":now}
        with self.db:
            live = self.db.execute("SELECT state,version,stale FROM claim_heads WHERE claim_id=?",
                                   (claim_id,)).fetchone()
            if live != row:
                raise KnowledgeStateError("claim changed during transition; retry against current version")
            self.db.execute("UPDATE claim_heads SET state=?,version=?,stale=? WHERE claim_id=?",
                            (target_state,version+1,1 if target_state=="STALE" else 0,claim_id))
            event["record_hash"] = self._append_event(event)
        return event

    def claim(self, claim_id):
        row = self.db.execute("SELECT state,version,stale FROM claim_heads WHERE claim_id=?",
                              (claim_id,)).fetchone()
        if row is None:
            return None
        return {"claim_id":claim_id,"state":row[0],"version":row[1],"stale":bool(row[2])}

    def snapshot(self):
        nodes = [{"node_id":n,"node_type":t,"payload":json.loads(p),"version":v}
                 for n,t,p,v in self.db.execute(
                     "SELECT node_id,node_type,payload_json,version FROM knowledge_nodes ORDER BY node_id")]
        edges = [{"source_id":s,"dependent_id":d,"relation":r}
                 for s,d,r in self.db.execute(
                     "SELECT source_id,dependent_id,relation FROM knowledge_edges ORDER BY source_id,dependent_id,relation")]
        claims = [{"claim_id":c,"state":s,"version":v,"stale":bool(st)}
                  for c,s,v,st in self.db.execute(
                      "SELECT claim_id,state,version,stale FROM claim_heads ORDER BY claim_id")]
        body = {"schema":"imia.knowledge-state-snapshot/1.0",
                "nodes":nodes,"dependencies":edges,"claims":claims}
        snap_digest = _digest(body)
        snapshot_id = str(uuid.uuid4())
        created = datetime.now(timezone.utc).isoformat()
        with self.db:
            self.db.execute("INSERT INTO knowledge_snapshots VALUES(?,?,?,?)",
                            (snapshot_id,_canonical(body),snap_digest,created))
        return {"snapshot_id":snapshot_id,"snapshot":body,
                "snapshot_digest":snap_digest,"created_at":created}

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        for event_json, prev, stored in self.db.execute(
            "SELECT event_json,previous_hash,record_hash FROM state_events ORDER BY seq"):
            event = json.loads(event_json)
            body = dict(event,previous_hash=prev)
            if prev != previous or _digest(body) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def verify_snapshot(self, snapshot_id):
        row = self.db.execute("SELECT snapshot_json,snapshot_digest FROM knowledge_snapshots WHERE snapshot_id=?",
                              (snapshot_id,)).fetchone()
        if row is None:
            return {"valid":False,"reason":"snapshot not found"}
        return {"valid":_digest(json.loads(row[0]))==row[1],"snapshot_digest":row[1]}
