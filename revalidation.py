"""Persistent revalidation queue for explicit change events (prototype)."""
import sqlite3
from engine import Store
from gate import Gate

class Revalidation:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS change_events (
          event_id TEXT PRIMARY KEY, root TEXT NOT NULL, valid_at TEXT NOT NULL,
          known_at TEXT NOT NULL, reason TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS revalidation_queue (
          event_id TEXT NOT NULL, claim TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDING',
          version TEXT, review_seq INTEGER, review_floor INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(event_id, claim));
        ''')
        self.db.commit()
        self.store = Store(path)
        self.gate = Gate(path)

    def enqueue(self, event_id, root, valid_at, known_at, reason):
        from engine import stamp
        if not all(isinstance(s,str) and s.strip() for s in (event_id,root,reason)):
            raise ValueError('event ID, root and reason required')
        valid_at, known_at = stamp(valid_at), stamp(known_at)
        data = (root, valid_at, known_at, reason)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old = self.db.execute('SELECT root,valid_at,known_at,reason FROM change_events WHERE event_id=?',(event_id,)).fetchone()
            if old:
                if old != data:
                    raise ValueError('event ID reused with different payload')
                return self.items(event_id)
            affected = {root, *self.store.affected(root,valid_at,known_at)}
            self.db.execute('INSERT INTO change_events VALUES (?,?,?,?,?)',(event_id,*data))
            floor = self.db.execute('SELECT COALESCE(MAX(seq),0) FROM reviews').fetchone()[0]
            self.db.executemany('INSERT INTO revalidation_queue(event_id,claim,review_floor) VALUES (?,?,?)',[(event_id,c,floor) for c in sorted(affected)])
        return self.items(event_id)

    def items(self, event_id=None):
        sql='SELECT event_id,claim,status,version,review_seq FROM revalidation_queue'
        args=()
        if event_id is not None:
            sql+=' WHERE event_id=?'; args=(event_id,)
        return [dict(zip(('event_id','claim','status','version','review_seq'),r)) for r in self.db.execute(sql+' ORDER BY event_id,claim',args)]

    def pending(self, claim):
        return self.db.execute("SELECT 1 FROM revalidation_queue WHERE claim=? AND status='PENDING' LIMIT 1",(claim,)).fetchone() is not None

    def resolve(self, event_id, claim, version, review_seq):
        # Require a supported/reproduced review for this version, recorded after
        # the queue item was created. Review sequence watermark is captured below.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row=self.db.execute('SELECT status,review_floor FROM revalidation_queue WHERE event_id=? AND claim=?',(event_id,claim)).fetchone()
            if not row or row[0]!='PENDING': raise ValueError('pending item required')
            review=self.db.execute('SELECT seq,state FROM reviews WHERE claim=? AND version=? ORDER BY seq DESC LIMIT 1',(claim,version)).fetchone()
            if not review or review[0]!=review_seq or review[0]<=row[1] or review[1] not in ('SUPPORTED','REPRODUCED'):
                raise ValueError('fresh accepted review required')
            self.db.execute("UPDATE revalidation_queue SET status='RESOLVED',version=?,review_seq=? WHERE event_id=? AND claim=?",(version,review_seq,event_id,claim))

    def close(self):
        self.store.close(); self.gate.close(); self.db.close()
