"""M72: persistent evidence-guided hypothesis development and experiment prioritization.

Scores prioritize research effort; they are not probabilities of truth or proof.
Evidence and experiment outcomes are caller-supplied and remain provenance-linked
assertions until independently authenticated by later assurance milestones.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
import sqlite3
from pathlib import Path
from typing import Any, Mapping


class HypothesisError(ValueError):
    """Invalid hypothesis, evidence, experiment, or lifecycle operation."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _event_hash(sequence: int, kind: str, payload: str, previous: str) -> str:
    body = {"sequence": sequence, "kind": kind,
            "payload": json.loads(payload), "previous_hash": previous}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    statement: str
    assumptions: tuple[str, ...]
    predictions: tuple[str, ...]
    falsification_criteria: tuple[str, ...]
    parent_id: str | None = None


@dataclass(frozen=True)
class PriorityWeights:
    novelty: float = 1.0
    evidence: float = 1.0
    information_gain: float = 1.0
    testability: float = 1.0
    relevance: float = 1.0
    cost: float = 1.0
    uncertainty: float = 1.0


class EvidenceGuidedHypothesisEngine:
    """SQLite-backed hypothesis, evidence, experiment, and audit engine.

    The engine preserves positive and negative evidence, records falsification
    criteria before testing, and ranks work using transparent caller-provided
    estimates. A high priority score never means a hypothesis is true.
    """

    VALID_POLARITIES = {"SUPPORTS", "CONTRADICTS", "NEUTRAL"}
    VALID_OUTCOMES = {"SUPPORTS", "CONTRADICTS", "INCONCLUSIVE"}
    VALID_STATES = {
        "GENERATED", "STRUCTURED", "EVIDENCE_MAPPED", "TESTED",
        "ADVERSARIALLY_CHALLENGED", "REFINED", "REJECTED", "INCONCLUSIVE",
    }

    def __init__(self, database_path: str | Path):
        self.path = str(Path(database_path))
        self._db = sqlite3.connect(self.path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS m72_hypotheses (
                hypothesis_id TEXT PRIMARY KEY,
                statement TEXT NOT NULL,
                assumptions_json TEXT NOT NULL,
                predictions_json TEXT NOT NULL,
                falsification_json TEXT NOT NULL,
                parent_id TEXT,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(parent_id) REFERENCES m72_hypotheses(hypothesis_id)
            );
            CREATE TABLE IF NOT EXISTS m72_evidence (
                evidence_id TEXT PRIMARY KEY,
                hypothesis_id TEXT NOT NULL,
                polarity TEXT NOT NULL,
                description TEXT NOT NULL,
                quality REAL NOT NULL,
                provenance_refs_json TEXT NOT NULL,
                limitations TEXT NOT NULL,
                FOREIGN KEY(hypothesis_id) REFERENCES m72_hypotheses(hypothesis_id)
            );
            CREATE TABLE IF NOT EXISTS m72_experiments (
                experiment_id TEXT PRIMARY KEY,
                hypothesis_id TEXT NOT NULL,
                description TEXT NOT NULL,
                expected_information_gain REAL NOT NULL,
                relevance REAL NOT NULL,
                estimated_cost REAL NOT NULL,
                uncertainty REAL NOT NULL,
                outcome TEXT,
                result_ref TEXT,
                FOREIGN KEY(hypothesis_id) REFERENCES m72_hypotheses(hypothesis_id)
            );
            CREATE TABLE IF NOT EXISTS m72_events (
                sequence INTEGER PRIMARY KEY,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL UNIQUE
            );
            CREATE TRIGGER IF NOT EXISTS m72_events_no_update
            BEFORE UPDATE ON m72_events BEGIN
                SELECT RAISE(ABORT, 'M72 events are append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS m72_events_no_delete
            BEFORE DELETE ON m72_events BEGIN
                SELECT RAISE(ABORT, 'M72 events are append-only');
            END;
        """)
        self._db.commit()
        self.verify()

    def close(self) -> None:
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    @staticmethod
    def _required_text(value: Any, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise HypothesisError(f"{field} must be a non-empty string")
        return value.strip()

    @staticmethod
    def _text_tuple(values: Any, field: str, minimum: int = 1) -> tuple[str, ...]:
        if not isinstance(values, (list, tuple)):
            raise HypothesisError(f"{field} must be a list or tuple")
        result = tuple(v.strip() for v in values
                       if isinstance(v, str) and v.strip())
        if len(result) < minimum or len(result) != len(values):
            raise HypothesisError(f"{field} must contain at least {minimum} non-empty strings")
        return result

    def create_hypothesis(self, hypothesis_id: str, statement: str,
                          assumptions, predictions, falsification_criteria,
                          parent_id: str | None = None) -> dict[str, Any]:
        hid = self._required_text(hypothesis_id, "hypothesis_id")
        stmt = self._required_text(statement, "statement")
        ass = self._text_tuple(assumptions, "assumptions", 0)
        pred = self._text_tuple(predictions, "predictions")
        falsify = self._text_tuple(falsification_criteria, "falsification_criteria")
        if parent_id is not None:
            parent_id = self._required_text(parent_id, "parent_id")
            if not self.get_hypothesis(parent_id):
                raise HypothesisError("parent hypothesis does not exist")
            if parent_id == hid:
                raise HypothesisError("hypothesis cannot be its own parent")
        hypothesis = Hypothesis(hid, stmt, ass, pred, falsify, parent_id)
        with self._db:
            self._db.execute(
                "INSERT INTO m72_hypotheses "
                "(hypothesis_id,statement,assumptions_json,predictions_json,"
                "falsification_json,parent_id,state) VALUES(?,?,?,?,?,?,?)",
                (hid, stmt, _canonical(list(ass)), _canonical(list(pred)),
                 _canonical(list(falsify)), parent_id, "STRUCTURED"),
            )
        self._append("HYPOTHESIS_CREATED", asdict(hypothesis))
        return {"hypothesis_id": hid, "state": "STRUCTURED"}

    def get_hypothesis(self, hypothesis_id: str) -> dict[str, Any] | None:
        row = self._db.execute(
            "SELECT hypothesis_id,statement,assumptions_json,predictions_json,"
            "falsification_json,parent_id,state FROM m72_hypotheses WHERE hypothesis_id=?",
            (hypothesis_id,),
        ).fetchone()
        if row is None:
            return None
        return {"hypothesis_id": row[0], "statement": row[1],
                "assumptions": json.loads(row[2]), "predictions": json.loads(row[3]),
                "falsification_criteria": json.loads(row[4]), "parent_id": row[5],
                "state": row[6]}

    def add_evidence(self, evidence_id: str, hypothesis_id: str, polarity: str,
                     description: str, quality: float, provenance_refs,
                     limitations: str = "") -> dict[str, Any]:
        eid = self._required_text(evidence_id, "evidence_id")
        hid = self._required_text(hypothesis_id, "hypothesis_id")
        desc = self._required_text(description, "description")
        pol = self._required_text(polarity, "polarity").upper()
        if pol not in self.VALID_POLARITIES:
            raise HypothesisError("polarity must be SUPPORTS, CONTRADICTS, or NEUTRAL")
        if not isinstance(quality, (int, float)) or isinstance(quality, bool) or not math.isfinite(quality) or not 0 <= quality <= 1:
            raise HypothesisError("quality must be a finite number in [0, 1]")
        refs = self._text_tuple(provenance_refs, "provenance_refs")
        lim = limitations.strip() if isinstance(limitations, str) else None
        if lim is None:
            raise HypothesisError("limitations must be a string")
        if not self.get_hypothesis(hid):
            raise HypothesisError("unknown hypothesis")
        with self._db:
            self._db.execute(
                "INSERT INTO m72_evidence VALUES(?,?,?,?,?,?,?)",
                (eid, hid, pol, desc, float(quality), _canonical(list(refs)), lim),
            )
            self._db.execute(
                "UPDATE m72_hypotheses SET state='EVIDENCE_MAPPED' "
                "WHERE hypothesis_id=? AND state IN ('STRUCTURED','GENERATED')", (hid,)
            )
        payload = {"evidence_id": eid, "hypothesis_id": hid, "polarity": pol,
                   "description": desc, "quality": float(quality),
                   "provenance_refs": list(refs), "limitations": lim}
        self._append("EVIDENCE_ADDED", payload)
        return payload

    def propose_experiment(self, experiment_id: str, hypothesis_id: str,
                           description: str, expected_information_gain: float,
                           relevance: float, estimated_cost: float,
                           uncertainty: float) -> dict[str, Any]:
        eid = self._required_text(experiment_id, "experiment_id")
        hid = self._required_text(hypothesis_id, "hypothesis_id")
        desc = self._required_text(description, "description")
        if not self.get_hypothesis(hid):
            raise HypothesisError("unknown hypothesis")
        eig = self._unit(expected_information_gain, "expected_information_gain")
        rel = self._unit(relevance, "relevance")
        unc = self._unit(uncertainty, "uncertainty")
        if not isinstance(estimated_cost, (int, float)) or isinstance(estimated_cost, bool) or not math.isfinite(estimated_cost) or estimated_cost <= 0:
            raise HypothesisError("estimated_cost must be finite and greater than zero")
        with self._db:
            self._db.execute(
                "INSERT INTO m72_experiments "
                "(experiment_id,hypothesis_id,description,expected_information_gain,"
                "relevance,estimated_cost,uncertainty) VALUES(?,?,?,?,?,?,?)",
                (eid, hid, desc, eig, rel, float(estimated_cost), unc),
            )
        payload = {"experiment_id": eid, "hypothesis_id": hid,
                   "description": desc, "expected_information_gain": eig,
                   "relevance": rel, "estimated_cost": float(estimated_cost),
                   "uncertainty": unc}
        self._append("EXPERIMENT_PROPOSED", payload)
        return payload

    @staticmethod
    def _unit(value: float, field: str) -> float:
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 1:
            raise HypothesisError(f"{field} must be a finite number in [0, 1]")
        return float(value)

    def record_experiment(self, experiment_id: str, outcome: str,
                          result_ref: str) -> dict[str, Any]:
        eid = self._required_text(experiment_id, "experiment_id")
        out = self._required_text(outcome, "outcome").upper()
        ref = self._required_text(result_ref, "result_ref")
        if out not in self.VALID_OUTCOMES:
            raise HypothesisError("invalid experiment outcome")
        row = self._db.execute(
            "SELECT hypothesis_id,outcome FROM m72_experiments WHERE experiment_id=?",
            (eid,),
        ).fetchone()
        if row is None:
            raise HypothesisError("unknown experiment")
        if row[1] is not None:
            raise HypothesisError("experiment outcome is immutable once recorded")
        hid = row[0]
        with self._db:
            self._db.execute(
                "UPDATE m72_experiments SET outcome=?,result_ref=? WHERE experiment_id=?",
                (out, ref, eid),
            )
            state = "INCONCLUSIVE" if out == "INCONCLUSIVE" else "TESTED"
            self._db.execute("UPDATE m72_hypotheses SET state=? WHERE hypothesis_id=?",
                             (state, hid))
        payload = {"experiment_id": eid, "hypothesis_id": hid,
                   "outcome": out, "result_ref": ref}
        self._append("EXPERIMENT_RECORDED", payload)
        return payload

    def challenge(self, hypothesis_id: str, challenge_ref: str,
                  finding: str) -> dict[str, Any]:
        hid = self._required_text(hypothesis_id, "hypothesis_id")
        ref = self._required_text(challenge_ref, "challenge_ref")
        text = self._required_text(finding, "finding")
        if not self.get_hypothesis(hid):
            raise HypothesisError("unknown hypothesis")
        with self._db:
            self._db.execute(
                "UPDATE m72_hypotheses SET state='ADVERSARIALLY_CHALLENGED' "
                "WHERE hypothesis_id=?", (hid,)
            )
        payload = {"hypothesis_id": hid, "challenge_ref": ref, "finding": text}
        self._append("ADVERSARIAL_CHALLENGE", payload)
        return payload

    def refine_hypothesis(self, parent_id: str, hypothesis_id: str,
                          statement: str, assumptions, predictions,
                          falsification_criteria) -> dict[str, Any]:
        result = self.create_hypothesis(
            hypothesis_id, statement, assumptions, predictions,
            falsification_criteria, parent_id=parent_id,
        )
        self._append("HYPOTHESIS_REFINED", {
            "parent_id": parent_id, "hypothesis_id": hypothesis_id,
        })
        return {**result, "parent_id": parent_id, "relation": "REFINES"}

    def rank_hypotheses(self, weights: PriorityWeights | None = None) -> list[dict[str, Any]]:
        w = weights or PriorityWeights()
        if not isinstance(w, PriorityWeights):
            raise HypothesisError("weights must be PriorityWeights")
        vals = asdict(w)
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v < 0 for v in vals.values()):
            raise HypothesisError("priority weights must be finite and non-negative")
        rows = self._db.execute(
            "SELECT hypothesis_id,state FROM m72_hypotheses ORDER BY hypothesis_id"
        ).fetchall()
        ranked = []
        for hid, state in rows:
            ev = self._db.execute(
                "SELECT polarity,quality FROM m72_evidence WHERE hypothesis_id=?", (hid,)
            ).fetchall()
            support = sum(q for p, q in ev if p == "SUPPORTS")
            contra = sum(q for p, q in ev if p == "CONTRADICTS")
            evidence_score = support / (support + contra) if support + contra else 0.0
            exp = self._db.execute(
                "SELECT expected_information_gain,relevance,estimated_cost,uncertainty "
                "FROM m72_experiments WHERE hypothesis_id=? AND outcome IS NULL", (hid,)
            ).fetchall()
            if exp:
                best = max((eig * rel / cost * (0.5 + 0.5 * unc)
                            for eig, rel, cost, unc in exp), default=0.0)
                info_gain = min(1.0, best)
                testability = max((eig for eig, _, _, _ in exp), default=0.0)
                relevance = max((rel for _, rel, _, _ in exp), default=0.0)
                cost = min(c for _, _, c, _ in exp)
                uncertainty = max((u for _, _, _, u in exp), default=0.0)
            else:
                info_gain = testability = relevance = uncertainty = 0.0
                cost = 1.0
            novelty = 0.5  # Explicit neutral prior until a novelty assessment is supplied.
            positive = (w.novelty * novelty + w.evidence * evidence_score
                        + w.information_gain * info_gain + w.testability * testability
                        + w.relevance * relevance)
            penalty = w.cost * min(1.0, cost / (1.0 + cost)) + w.uncertainty * uncertainty
            score = positive - penalty
            ranked.append({
                "hypothesis_id": hid, "state": state, "priority_score": round(score, 8),
                "evidence_score": round(evidence_score, 8),
                "supporting_evidence_count": sum(1 for p, _ in ev if p == "SUPPORTS"),
                "contradicting_evidence_count": sum(1 for p, _ in ev if p == "CONTRADICTS"),
                "open_experiment_count": len(exp),
                "score_is_truth_probability": False,
            })
        return sorted(ranked, key=lambda item: (-item["priority_score"], item["hypothesis_id"]))

    def select_experiment(self, hypothesis_id: str | None = None) -> dict[str, Any] | None:
        sql = ("SELECT experiment_id,hypothesis_id,description,expected_information_gain,"
               "relevance,estimated_cost,uncertainty FROM m72_experiments "
               "WHERE outcome IS NULL")
        args: tuple[Any, ...] = ()
        if hypothesis_id is not None:
            sql += " AND hypothesis_id=?"
            args = (self._required_text(hypothesis_id, "hypothesis_id"),)
        rows = self._db.execute(sql, args).fetchall()
        if not rows:
            return None
        def score(row):
            eig, rel, cost, unc = row[3:]
            return eig * rel * (0.5 + 0.5 * unc) / cost
        row = max(rows, key=lambda r: (score(r), r[0]))
        return {"experiment_id": row[0], "hypothesis_id": row[1],
                "description": row[2], "expected_information_gain": row[3],
                "relevance": row[4], "estimated_cost": row[5],
                "uncertainty": row[6], "selection_score": round(score(row), 8),
                "selection_basis": "caller-estimated information gain, relevance, cost, uncertainty"}

    def evidence(self, hypothesis_id: str) -> list[dict[str, Any]]:
        hid = self._required_text(hypothesis_id, "hypothesis_id")
        rows = self._db.execute(
            "SELECT evidence_id,polarity,description,quality,provenance_refs_json,limitations "
            "FROM m72_evidence WHERE hypothesis_id=? ORDER BY evidence_id", (hid,)
        ).fetchall()
        return [{"evidence_id": r[0], "polarity": r[1], "description": r[2],
                 "quality": r[3], "provenance_refs": json.loads(r[4]),
                 "limitations": r[5]} for r in rows]

    def history(self) -> list[dict[str, Any]]:
        rows = self._db.execute(
            "SELECT sequence,kind,payload,previous_hash,event_hash "
            "FROM m72_events ORDER BY sequence"
        ).fetchall()
        return [{"sequence": r[0], "kind": r[1], "payload": json.loads(r[2]),
                 "previous_hash": r[3], "event_hash": r[4]} for r in rows]

    def verify(self) -> bool:
        previous = "0" * 64
        rows = self._db.execute(
            "SELECT sequence,kind,payload,previous_hash,event_hash "
            "FROM m72_events ORDER BY sequence"
        ).fetchall()
        for expected, row in enumerate(rows, 1):
            sequence, kind, payload, prev, digest = row
            if sequence != expected or prev != previous:
                raise HypothesisError("M72 event sequence or hash linkage mismatch")
            if _canonical(json.loads(payload)) != payload:
                raise HypothesisError("M72 event payload is not canonical")
            if _event_hash(sequence, kind, payload, prev) != digest:
                raise HypothesisError("M72 event hash mismatch")
            previous = digest
        return True

    def _append(self, kind: str, payload: Mapping[str, Any]) -> None:
        encoded = _canonical(dict(payload))
        with self._db:
            row = self._db.execute(
                "SELECT sequence,event_hash FROM m72_events ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            sequence = row[0] + 1 if row else 1
            previous = row[1] if row else "0" * 64
            digest = _event_hash(sequence, kind, encoded, previous)
            self._db.execute("INSERT INTO m72_events VALUES(?,?,?,?,?)",
                             (sequence, kind, encoded, previous, digest))
