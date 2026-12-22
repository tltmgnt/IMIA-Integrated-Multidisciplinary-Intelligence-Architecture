"""Persistent at-least-once assurance job leases (local SQLite prototype)."""
import sqlite3
import uuid


class AssuranceScheduler:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS assurance_jobs (
            job_key TEXT PRIMARY KEY, node TEXT NOT NULL, due REAL NOT NULL,
            state TEXT NOT NULL, token TEXT, lease_until REAL,
            attempts INTEGER NOT NULL DEFAULT 0, result TEXT)""")
        self.db.commit()

    def close(self):
        self.db.close()

    def enqueue(self, key, node, due):
        """Idempotent for identical key, node and deadline; reject collisions."""
        if not key or not node:
            raise ValueError("key and node required")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO assurance_jobs "
                            "(job_key,node,due,state) VALUES (?,?,?,'pending')",
                            (key, node, due))
            row = self.db.execute("SELECT * FROM assurance_jobs WHERE job_key=?",
                                  (key,)).fetchone()
            if row["node"] != node or row["due"] != due:
                raise ValueError("job key collision")
        return key

    def claim(self, now, lease_seconds=60):
        """Atomically claim one due job, including expired leases."""
        if lease_seconds <= 0:
            raise ValueError("positive lease required")
        token = uuid.uuid4().hex
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("""SELECT job_key FROM assurance_jobs
                WHERE due <= ? AND (state='pending' OR
                (state='leased' AND lease_until <= ?))
                ORDER BY due, job_key LIMIT 1""", (now, now)).fetchone()
            if row is None:
                return None
            key = row["job_key"]
            self.db.execute("""UPDATE assurance_jobs SET state='leased',
                token=?, lease_until=?, attempts=attempts+1 WHERE job_key=?""",
                (token, now + lease_seconds, key))
            result = self.db.execute("SELECT * FROM assurance_jobs WHERE job_key=?",
                                     (key,)).fetchone()
            return dict(result)

    def finish(self, key, token, now, result):
        """Only a current, unexpired lease can acknowledge completion."""
        with self.db:
            cur = self.db.execute("""UPDATE assurance_jobs SET state='done',
                result=?, token=NULL, lease_until=NULL WHERE job_key=?
                AND state='leased' AND token=? AND lease_until > ?""",
                (result, key, token, now))
            return cur.rowcount == 1

    def retry(self, key, token, now, due):
        """Release a current lease for later retry."""
        if due < now:
            raise ValueError("retry cannot precede now")
        with self.db:
            cur = self.db.execute("""UPDATE assurance_jobs SET state='pending',
                due=?, token=NULL, lease_until=NULL WHERE job_key=?
                AND state='leased' AND token=? AND lease_until > ?""",
                (due, key, token, now))
            return cur.rowcount == 1

    def get(self, key):
        row = self.db.execute("SELECT * FROM assurance_jobs WHERE job_key=?",
                              (key,)).fetchone()
        return dict(row) if row else None
