"""Persistent bitemporal research event store (prototype)."""
import sqlite3, json
from datetime import datetime, timezone

def stamp(value):
    d = datetime.fromisoformat(value.replace("Z","+00:00"))
    if d.tzinfo is None:
        raise ValueError("timezone required")
    return d.astimezone(timezone.utc).isoformat(timespec="microseconds")

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, recorded TEXT NOT NULL, payload TEXT NOT NULL)")
        self.db.commit()

    def append(self, claim_id, statement, valid_from, recorded_at, valid_until=None, dependencies=(), evidence=()):
        start, recorded = stamp(valid_from), stamp(recorded_at)
        end = stamp(valid_until) if valid_until else None
        if end and end <= start:
            raise ValueError("invalid interval")
        if not claim_id or not statement:
            raise ValueError("claim and statement required")
        payload = dict(claim_id=claim_id, statement=statement, valid_from=start, valid_until=end,
                       dependencies=list(dependencies), evidence=list(evidence))
        with self.db:
            self.db.execute("INSERT INTO events(recorded,payload) VALUES (?,?)", (recorded,json.dumps(payload)))
        return payload

    def replay(self, valid_at, known_at):
        v, k = stamp(valid_at), stamp(known_at)
        state = {}
        for recorded, raw in self.db.execute("SELECT recorded,payload FROM events WHERE recorded<=? ORDER BY recorded,seq", (k,)):
            c = json.loads(raw)
            # Latest recorded version of each claim replaces earlier versions.
            state[c["claim_id"]] = c
        return {i:c for i,c in state.items() if c["valid_from"] <= v and (not c["valid_until"] or v < c["valid_until"])}

    def affected(self, claim_id, valid_at, known_at):
        state = self.replay(valid_at, known_at)
        seen = {claim_id}
        while True:
            new = {i for i,c in state.items() if set(c["dependencies"]) & seen}
            if new <= seen:
                return sorted(seen - {claim_id})
            seen |= new

    def export(self):
        return [{"sequence":seq,"recorded_at":r,"claim":json.loads(p)}
                for seq,r,p in self.db.execute("SELECT seq,recorded,payload FROM events ORDER BY seq")]

    def close(self):
        self.db.close()
