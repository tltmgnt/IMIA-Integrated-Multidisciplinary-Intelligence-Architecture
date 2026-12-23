"""M64: evidence-guided comparison and evolution of competing hypotheses.

Candidate explanations and their predictions are supplied by researchers.
M64 scores them against recorded observations, preserves ancestry and negative
outcomes, and identifies experiments where candidates disagree most. It does
not invent causal mechanisms, execute experiments, or promote scientific claims.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
import sqlite3
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    statement: str
    predictions: dict[str, float]
    parent_hypothesis_id: Optional[str] = None
    provenance_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Evidence:
    experiment_id: str
    observed_value: float
    provenance_id: str


@dataclass(frozen=True)
class HypothesisAssessment:
    hypothesis_id: str
    status: str
    evidence_count: int
    mean_absolute_error: Optional[float]
    residuals: tuple[dict, ...]
    missing_experiments: tuple[str, ...]


@dataclass(frozen=True)
class EvolutionResult:
    evolution_id: str
    assessments: tuple[dict, ...]
    ranking: tuple[str, ...]
    discriminating_experiments: tuple[dict, ...]
    unresolved_ties: tuple[tuple[str, ...], ...]
    limitations: tuple[str, ...]


class HypothesisEvolutionEngine:
    """Compare researcher-supplied alternatives and preserve version lineage."""

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        self.database_path = str(database_path)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS evolutions (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    evolution_id TEXT NOT NULL UNIQUE,
                    payload TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS hypothesis_versions (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    hypothesis_id TEXT NOT NULL,
                    parent_hypothesis_id TEXT,
                    statement TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
            """)

    def _connect(self):
        db = sqlite3.connect(self.database_path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _validate_hypotheses(hypotheses: Iterable[Hypothesis]) -> list[Hypothesis]:
        rows = list(hypotheses)
        if len(rows) < 2:
            raise ValueError("at least two competing hypotheses are required")
        seen = set()
        for h in rows:
            if not isinstance(h, Hypothesis):
                raise TypeError("hypotheses must contain Hypothesis records")
            if not h.hypothesis_id.strip() or not h.statement.strip():
                raise ValueError("hypothesis ID and statement must be non-empty")
            if h.hypothesis_id in seen:
                raise ValueError("hypothesis IDs must be unique within an evolution")
            seen.add(h.hypothesis_id)
            if not h.predictions:
                raise ValueError("each hypothesis must provide at least one prediction")
            for experiment_id, value in h.predictions.items():
                if not str(experiment_id).strip() or not math.isfinite(value):
                    raise ValueError("prediction experiment IDs and values must be valid")
        return rows

    @staticmethod
    def _validate_evidence(evidence: Iterable[Evidence]) -> list[Evidence]:
        rows = list(evidence)
        seen = set()
        for e in rows:
            if not isinstance(e, Evidence):
                raise TypeError("evidence must contain Evidence records")
            if not e.experiment_id.strip() or not e.provenance_id.strip():
                raise ValueError("experiment and provenance IDs must be non-empty")
            if not math.isfinite(e.observed_value):
                raise ValueError("observed values must be finite")
            if e.experiment_id in seen:
                raise ValueError("evidence experiment IDs must be unique per assessment")
            seen.add(e.experiment_id)
        return rows

    def compare(
        self,
        evolution_id: str,
        hypotheses: Iterable[Hypothesis],
        evidence: Iterable[Evidence],
        *,
        error_tolerance: float,
        minimum_evidence: int = 1,
        tie_tolerance: float = 1e-9,
        max_discriminating_experiments: int = 5,
    ) -> EvolutionResult:
        if not evolution_id.strip():
            raise ValueError("evolution_id must be non-empty")
        if not math.isfinite(error_tolerance) or error_tolerance < 0:
            raise ValueError("error_tolerance must be finite and non-negative")
        if minimum_evidence < 1 or max_discriminating_experiments < 0:
            raise ValueError("minimum_evidence must be positive and experiment limit non-negative")
        if not math.isfinite(tie_tolerance) or tie_tolerance < 0:
            raise ValueError("tie_tolerance must be finite and non-negative")

        candidates = self._validate_hypotheses(hypotheses)
        observations = self._validate_evidence(evidence)
        observed_ids = {e.experiment_id for e in observations}
        assessments = []
        scored = []
        for h in candidates:
            matched = [e for e in observations if e.experiment_id in h.predictions]
            residuals = tuple({
                "experiment_id": e.experiment_id,
                "predicted": h.predictions[e.experiment_id],
                "observed": e.observed_value,
                "residual": h.predictions[e.experiment_id] - e.observed_value,
                "provenance_id": e.provenance_id,
            } for e in matched)
            mae = (
                sum(abs(item["residual"]) for item in residuals) / len(residuals)
                if residuals else None
            )
            missing = tuple(sorted(observed_ids - set(h.predictions)))
            if len(matched) < minimum_evidence:
                status = "UNDERDETERMINED"
            elif mae is not None and mae <= error_tolerance:
                status = "CONSISTENT_WITH_EVIDENCE"
            else:
                status = "CONTRADICTED_BY_EVIDENCE"
            assessment = HypothesisAssessment(
                h.hypothesis_id, status, len(matched), mae, residuals, missing
            )
            assessments.append(asdict(assessment))
            if mae is not None and len(matched) >= minimum_evidence:
                scored.append((mae, h.hypothesis_id))

        scored.sort(key=lambda x: (x[0], x[1]))
        ranking = tuple(hid for _, hid in scored)
        ties = []
        groups: list[list[str]] = []
        for score, hid in scored:
            if not groups or abs(score - next(s for s, name in scored if name == groups[-1][0])) > tie_tolerance:
                groups.append([hid])
            else:
                groups[-1].append(hid)
        ties = [tuple(group) for group in groups if len(group) > 1]

        # Recommend the unobserved experiment on which supplied candidates
        # disagree most. This is design guidance, not a claim of utility/feasibility.
        unobserved = sorted(set().union(*(set(h.predictions) for h in candidates)) - observed_ids)
        discrimination = []
        for experiment_id in unobserved:
            values = [(h.hypothesis_id, h.predictions[experiment_id])
                      for h in candidates if experiment_id in h.predictions]
            if len(values) >= 2:
                numeric = [v for _, v in values]
                discrimination.append({
                    "experiment_id": experiment_id,
                    "prediction_spread": max(numeric) - min(numeric),
                    "candidate_predictions": dict(sorted(values)),
                    "reason": "supplied hypotheses predict different outcomes",
                })
        discrimination.sort(key=lambda x: (-x["prediction_spread"], x["experiment_id"]))
        discrimination = discrimination[:max_discriminating_experiments]

        limitations = (
            "Hypothesis statements, predictions, evidence, and provenance are caller-supplied.",
            "Prediction error is descriptive and depends on the supplied measurement scale.",
            "Consistency with observations does not establish causality or scientific truth.",
            "Discriminating experiments are recommendations only; feasibility and information gain are not established.",
            "No hypothesis is automatically accepted, and no external claim lifecycle is modified.",
        )
        result = EvolutionResult(
            evolution_id, tuple(assessments), ranking, tuple(discrimination),
            tuple(ties), limitations,
        )
        payload = {
            "result": asdict(result),
            "hypotheses": [asdict(h) for h in candidates],
            "evidence": [asdict(e) for e in observations],
            "criteria": {
                "error_tolerance": error_tolerance,
                "minimum_evidence": minimum_evidence,
                "tie_tolerance": tie_tolerance,
                "max_discriminating_experiments": max_discriminating_experiments,
            },
        }
        with self._connect() as db:
            db.execute(
                "INSERT INTO evolutions(evolution_id,payload) VALUES(?,?)",
                (evolution_id, json.dumps(payload, sort_keys=True, allow_nan=False)),
            )
            for h in candidates:
                db.execute(
                    "INSERT INTO hypothesis_versions(hypothesis_id,parent_hypothesis_id,statement,payload) VALUES(?,?,?,?)",
                    (h.hypothesis_id, h.parent_hypothesis_id, h.statement,
                     json.dumps(asdict(h), sort_keys=True, allow_nan=False)),
                )
        return result

    def lineage(self, hypothesis_id: str) -> list[dict]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT hypothesis_id,parent_hypothesis_id,statement,payload "
                "FROM hypothesis_versions WHERE hypothesis_id=? OR parent_hypothesis_id=? "
                "ORDER BY sequence",
                (hypothesis_id, hypothesis_id),
            ).fetchall()
        return [{
            "hypothesis_id": row["hypothesis_id"],
            "parent_hypothesis_id": row["parent_hypothesis_id"],
            "statement": row["statement"],
            "hypothesis": json.loads(row["payload"]),
        } for row in rows]

    def history(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM evolutions ORDER BY sequence").fetchall()
        return [json.loads(row["payload"]) for row in rows]
