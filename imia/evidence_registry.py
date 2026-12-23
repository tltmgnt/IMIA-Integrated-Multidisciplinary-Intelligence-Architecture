"""Persistent experiment records and exact-output reproduction comparisons."""
import json
import sqlite3
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Experiment:
    identifier: str
    method: str
    version: str
    inputs: str
    output: str
    scope: str
    parent: str = ""


class Registry:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS experiments (
            id TEXT PRIMARY KEY, record TEXT NOT NULL,
            parent TEXT REFERENCES experiments(id))""")
        self.db.commit()

    def close(self):
        self.db.close()

    def add(self, experiment):
        if not all(isinstance(v, str) and v for v in (
            experiment.identifier, experiment.method, experiment.version,
            experiment.inputs, experiment.output, experiment.scope)):
            raise ValueError("explicit experiment metadata required")
        with self.db:
            self.db.execute("INSERT INTO experiments VALUES (?, ?, ?)",
                            (experiment.identifier, json.dumps(asdict(experiment)),
                             experiment.parent or None))

    def get(self, identifier):
        row = self.db.execute("SELECT record FROM experiments WHERE id = ?",
                              (identifier,)).fetchone()
        if row is None:
            raise KeyError(identifier)
        return Experiment(**json.loads(row[0]))

    def compare(self, original_id, reproduction_id):
        original, repeat = self.get(original_id), self.get(reproduction_id)
        if repeat.parent != original.identifier or repeat.identifier == original.identifier:
            raise ValueError("linked reproduction record required")
        if (original.method, original.version, original.inputs, original.scope) != (
                repeat.method, repeat.version, repeat.inputs, repeat.scope):
            return "INCONCLUSIVE"
        return "AGREEMENT" if original.output == repeat.output else "DISAGREEMENT"
