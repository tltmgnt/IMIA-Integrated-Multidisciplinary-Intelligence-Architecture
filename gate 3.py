"""Prototype evidence review gate; no automatic scientific truth determination."""
import json
import sqlite3
from datetime import datetime, timezone

STATES = {'PROPOSED', 'UNDER_REVIEW', 'SUPPORTED', 'REPRODUCED', 'REJECTED', 'INCONCLUSIVE'}
ALLOWED = {
    'PROPOSED': {'UNDER_REVIEW'},
    'UNDER_REVIEW': {'SUPPORTED', 'REJECTED', 'INCONCLUSIVE'},
    'SUPPORTED': {'REPRODUCED', 'UNDER_REVIEW'},
    'REPRODUCED': {'UNDER_REVIEW'},
    'REJECTED': {'UNDER_REVIEW'},
    'INCONCLUSIVE': {'UNDER_REVIEW'},
}

class Gate:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS reviews (seq INTEGER PRIMARY KEY, claim TEXT NOT NULL, version TEXT NOT NULL, state TEXT NOT NULL, reviewer TEXT NOT NULL, rationale TEXT NOT NULL, evidence TEXT NOT NULL, recorded TEXT NOT NULL)')
        self.db.commit()

    def history(self, claim, version):
        return [dict(zip(('seq','state','reviewer','rationale','evidence','recorded'), (s,t,r,a,json.loads(e),d)))
                for s,t,r,a,e,d in self.db.execute('SELECT seq,state,reviewer,rationale,evidence,recorded FROM reviews WHERE claim=? AND version=? ORDER BY seq', (claim,version))]

    def transition(self, claim, version, state, reviewer, rationale, evidence=()):
        if not all(isinstance(x,str) and x.strip() for x in (claim,version,reviewer,rationale)):
            raise ValueError('claim, version, reviewer and rationale required')
        if state not in STATES:
            raise ValueError('unknown state')
        if not isinstance(evidence,(list,tuple)) or not all(isinstance(x,str) and x.strip() for x in evidence):
            raise ValueError('evidence must be a list of nonempty references')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            h = self.history(claim,version)
            previous = h[-1]['state'] if h else None
            if (previous is None and state != 'PROPOSED') or (previous is not None and state not in ALLOWED[previous]):
                raise ValueError('transition not allowed')
            if state in ('SUPPORTED','REPRODUCED') and not evidence:
                raise ValueError('evidence references required')
            self.db.execute('INSERT INTO reviews(claim,version,state,reviewer,rationale,evidence,recorded) VALUES (?,?,?,?,?,?,?)',
                            (claim,version,state,reviewer,rationale,json.dumps(evidence),datetime.now(timezone.utc).isoformat()))
        return state

    def close(self):
        self.db.close()
