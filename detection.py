"""Structured change detection and explicit-polarity conflict screening."""
import hashlib
import json
from engine import stamp
from revalidation import Revalidation


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class Detector:
    """Detect changes on ingestion; reconcile can be retried after interruption.

    A proposition is a caller-supplied exact-match key (including scope), with
    a boolean polarity. This is not natural-language contradiction detection.
    """
    def __init__(self, path):
        self.r = Revalidation(path)
        self.db = self.r.db
        self.db.execute('''CREATE TABLE IF NOT EXISTS detected_changes (
            event_id TEXT PRIMARY KEY, root TEXT NOT NULL, valid_at TEXT NOT NULL,
            known_at TEXT NOT NULL, reason TEXT NOT NULL, dispatched INTEGER NOT NULL DEFAULT 0)''')
        self.db.commit()

    def scan(self, valid_at, known_at):
        """Compare consecutive recorded versions, including on restart.
        Scan all recorded events up to known_at. Queue only changes to a
        previously seen claim; use stable IDs so repeated scans are idempotent.
        """
        v, k = stamp(valid_at), stamp(known_at)
        previous = {}
        events = []
        for seq, recorded, raw in self.db.execute(
            'SELECT seq,recorded,payload FROM events WHERE recorded<=? ORDER BY recorded,seq', (k,)):
            c = json.loads(raw)
            root = c['claim_id']
            # Only versions effective at the requested valid time are compared.
            if not (c['valid_from'] <= v and (not c['valid_until'] or v < c['valid_until'])):
                continue
            normalized = dict(c)
            for key in ('dependencies', 'evidence'):
                normalized[key] = sorted(normalized[key])
            signature = digest(normalized)
            if root in previous and previous[root] != signature:
                eid = 'auto:' + digest([root, seq, v])
                events.append((eid, root, v, recorded, 'Structured claim version changed'))
            previous[root] = signature
        with self.db:
            self.db.executemany('INSERT OR IGNORE INTO detected_changes(event_id,root,valid_at,known_at,reason) VALUES (?,?,?,?,?)', events)
        return self.dispatch()

    def dispatch(self):
        """Retryable outbox; enqueue is idempotent, including after a crash."""
        rows = list(self.db.execute('SELECT event_id,root,valid_at,known_at,reason FROM detected_changes WHERE dispatched=0 ORDER BY event_id'))
        for eid, root, v, k, reason in rows:
            self.r.enqueue(eid, root, v, k, reason)
            with self.db:
                self.db.execute('UPDATE detected_changes SET dispatched=1 WHERE event_id=?', (eid,))
        return [row[0] for row in rows]

    def conflicts(self, valid_at, known_at, propositions):
        """Find opposing assertions for identical caller-supplied scoped keys.
        propositions maps claim IDs to (scope_key, bool); caller must supply
        metadata matching the replayed versions. Missing claims are ignored.
        """
        state = self.r.store.replay(valid_at, known_at)
        groups = {}
        for claim, pair in propositions.items():
            if claim not in state:
                continue
            if not isinstance(pair, (list, tuple)) or len(pair)!=2 or not isinstance(pair[0], str) or not pair[0].strip() or type(pair[1]) is not bool:
                raise ValueError('expected nonempty scoped key and boolean polarity')
            groups.setdefault(pair[0], {True: [], False: []})[pair[1]].append(claim)
        return [{'scope': key, 'positive': sorted(g[True]), 'negative': sorted(g[False])}
                for key, g in sorted(groups.items()) if g[True] and g[False]]

    def close(self):
        self.r.close()
