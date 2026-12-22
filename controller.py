"""Standalone SQLite acceptance controller; trusted attestations only."""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from reproduction import Reproduction, assess

class Controller:
    def __init__(self, path, min_independent=1):
        if type(min_independent) is not int or min_independent < 1:
            raise ValueError('positive integer threshold required')
        self.k = min_independent
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS claims(id TEXT, version TEXT, data TEXT NOT NULL, PRIMARY KEY(id,version));
        CREATE TABLE IF NOT EXISTS reproductions(id INTEGER PRIMARY KEY, claim TEXT, version TEXT, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, claim TEXT, version TEXT, resolved INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY, claim TEXT, version TEXT, accepted INTEGER, reasons TEXT, threshold INTEGER);
        ''')

    @contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def register(self, claim, version, author, institution, evidence):
        if not all(isinstance(x,str) and x.strip() for x in (claim,version,author,institution)):
            raise ValueError('identity required')
        if not isinstance(evidence,(tuple,list)) or not all(isinstance(x,str) and x.strip() for x in evidence):
            raise ValueError('invalid evidence')
        with self.transaction():
            self.db.execute('INSERT INTO claims VALUES (?,?,?)', (claim,version,json.dumps([author,institution,evidence])))

    def _require(self, claim, version):
        row = self.db.execute('SELECT data FROM claims WHERE id=? AND version=?',(claim,version)).fetchone()
        if row is None: raise KeyError((claim,version))
        return json.loads(row[0])

    def reproduce(self, r):
        if not isinstance(r, Reproduction): raise TypeError('Reproduction required')
        with self.transaction():
            self._require(r.claim_id,r.version)
            self.db.execute('INSERT INTO reproductions(claim,version,data) VALUES (?,?,?)',
                (r.claim_id,r.version,json.dumps(asdict(r))))

    def queue(self, task, claim, version):
        if not isinstance(task,str) or not task.strip(): raise ValueError('task ID required')
        with self.transaction():
            self._require(claim,version)
            self.db.execute('INSERT INTO tasks(id,claim,version) VALUES (?,?,?)',(task,claim,version))

    def resolve(self, task):
        # Administrative action only; caller must authorize and document review externally.
        with self.transaction():
            cur = self.db.execute('UPDATE tasks SET resolved=1 WHERE id=? AND resolved=0',(task,))
            if not cur.rowcount: raise KeyError(task)

    def _assess(self, claim, version):
        author, institution, evidence = self._require(claim,version)
        rows = self.db.execute('SELECT data FROM reproductions WHERE claim=? AND version=?',(claim,version)).fetchall()
        records = []
        for (data,) in rows:
            d=json.loads(data); d['evidence']=tuple(d['evidence']); records.append(Reproduction(**d))
        pending=frozenset(x[0] for x in self.db.execute('SELECT id FROM tasks WHERE claim=? AND version=? AND resolved=0',(claim,version)))
        return assess(claim_id=claim,version=version,author=author,institution=institution,
            evidence=tuple(evidence),reproductions=tuple(records),pending_tasks=pending,min_independent=self.k)

    def accept(self, claim, version):
        """Evaluate and audit atomically. This is the only acceptance API."""
        with self.transaction():
            decision=self._assess(claim,version)
            self.db.execute('INSERT INTO decisions(claim,version,accepted,reasons,threshold) VALUES (?,?,?,?,?)',
                (claim,version,int(decision.accepted),json.dumps(decision.reasons),self.k))
            return decision

    def accepted_now(self, claim, version):
        """Recheck policy, not a stale historical decision; not an authorization token."""
        with self.transaction():
            return self._assess(claim,version).accepted

    def history(self, claim, version):
        return self.db.execute('SELECT id,accepted,reasons,threshold FROM decisions WHERE claim=? AND version=? ORDER BY id',(claim,version)).fetchall()

    def close(self): self.db.close()
