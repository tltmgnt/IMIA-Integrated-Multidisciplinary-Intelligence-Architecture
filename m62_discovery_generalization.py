"""M62: transparent, evidence-preserving generalization assessment.

This module evaluates caller-supplied predictions against observations across
explicitly designated training and holdout domains. It does not infer scientific
truth, execute model code, or promote claims. A PASS means only that the supplied
predictions met the declared numerical criteria on the supplied holdout records.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
import sqlite3
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class Observation:
    dataset_id: str
    domain: str
    condition: str
    predicted: float
    observed: float
    provenance_id: str


@dataclass(frozen=True)
class Assessment:
    assessment_id: str
    hypothesis_id: str
    status: str
    training_count: int
    holdout_count: int
    holdout_domains: tuple[str, ...]
    mae: Optional[float]
    rmse: Optional[float]
    boundary_conditions: tuple[dict, ...]
    discrepancy_hypotheses: tuple[dict, ...]
    limitations: tuple[str, ...]


class DiscoveryGeneralizationEngine:
    """Persist append-only, reproducible generalization assessment records."""

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        self.database_path = str(database_path)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS assessments (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    assessment_id TEXT NOT NULL UNIQUE,
                    hypothesis_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
            """)

    def _connect(self):
        db = sqlite3.connect(self.database_path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _validate(observations: Iterable[Observation]) -> list[Observation]:
        rows = list(observations)
        if not rows:
            raise ValueError("at least one observation is required")
        for row in rows:
            if not isinstance(row, Observation):
                raise TypeError("observations must contain Observation records")
            for field in ("dataset_id", "domain", "condition", "provenance_id"):
                if not getattr(row, field).strip():
                    raise ValueError(f"{field} must be non-empty")
            if not math.isfinite(row.predicted) or not math.isfinite(row.observed):
                raise ValueError("predicted and observed values must be finite")
        return rows

    def assess(
        self,
        hypothesis_id: str,
        observations: Iterable[Observation],
        holdout_domains: Iterable[str],
        *,
        absolute_error_tolerance: float,
        minimum_training_records: int = 2,
        minimum_holdout_records: int = 2,
    ) -> Assessment:
        if not hypothesis_id.strip():
            raise ValueError("hypothesis_id must be non-empty")
        if not math.isfinite(absolute_error_tolerance) or absolute_error_tolerance < 0:
            raise ValueError("absolute_error_tolerance must be finite and non-negative")
        if minimum_training_records < 1 or minimum_holdout_records < 1:
            raise ValueError("minimum record counts must be positive")

        rows = self._validate(observations)
        holdouts = tuple(sorted(set(str(x).strip() for x in holdout_domains if str(x).strip())))
        if not holdouts:
            raise ValueError("at least one explicit holdout domain is required")
        all_domains = {r.domain for r in rows}
        if not set(holdouts).issubset(all_domains):
            raise ValueError("each holdout domain must have observations")
        train = [r for r in rows if r.domain not in holdouts]
        test = [r for r in rows if r.domain in holdouts]

        limitations = [
            "Domain assignment, predictions, observations, tolerances, and provenance IDs are caller-supplied.",
            "A passing numerical assessment is not proof, causal identification, or independent reproduction.",
            "Results generalize only to the supplied holdout records and declared measurement scale.",
        ]
        if {r.domain for r in train}.intersection(holdouts):
            raise ValueError("training and holdout domains must be disjoint")
        errors = [r.predicted - r.observed for r in test]
        mae = sum(abs(x) for x in errors) / len(errors) if errors else None
        rmse = math.sqrt(sum(x*x for x in errors) / len(errors)) if errors else None

        boundary = []
        for row in test:
            error = abs(row.predicted - row.observed)
            if error > absolute_error_tolerance:
                boundary.append({
                    "dataset_id": row.dataset_id, "domain": row.domain,
                    "condition": row.condition, "absolute_error": error,
                    "provenance_id": row.provenance_id,
                })

        # These are discrepancy descriptors for follow-up investigation, not
        # asserted causal explanations or newly discovered scientific laws.
        buckets: dict[tuple[str, str], list[float]] = {}
        for row in test:
            buckets.setdefault((row.domain, row.condition), []).append(
                abs(row.predicted - row.observed)
            )
        candidates = tuple(
            {
                "type": "condition_stratified_discrepancy",
                "domain": domain,
                "condition": condition,
                "mean_absolute_error": sum(vals) / len(vals),
                "records": len(vals),
                "interpretation": "candidate for targeted follow-up; cause not established",
            }
            for (domain, condition), vals in sorted(buckets.items())
            if sum(vals) / len(vals) > absolute_error_tolerance
        )

        if len(train) < minimum_training_records or len(test) < minimum_holdout_records:
            status = "INCONCLUSIVE"
            limitations.append("Insufficient records for the configured minimum counts.")
        elif boundary:
            status = "FAIL"
        else:
            status = "PASS"

        assessment_id = f"m62-{hypothesis_id}-{self._next_sequence()}"
        result = Assessment(
            assessment_id=assessment_id, hypothesis_id=hypothesis_id,
            status=status, training_count=len(train), holdout_count=len(test),
            holdout_domains=holdouts, mae=mae, rmse=rmse,
            boundary_conditions=tuple(boundary),
            discrepancy_hypotheses=candidates,
            limitations=tuple(limitations),
        )
        payload = {
            "assessment": asdict(result),
            "thresholds": {
                "absolute_error_tolerance": absolute_error_tolerance,
                "minimum_training_records": minimum_training_records,
                "minimum_holdout_records": minimum_holdout_records,
            },
            "observations": [asdict(r) for r in rows],
        }
        with self._connect() as db:
            db.execute(
                "INSERT INTO assessments(assessment_id,hypothesis_id,status,payload) VALUES(?,?,?,?)",
                (assessment_id, hypothesis_id, status,
                 json.dumps(payload, sort_keys=True, allow_nan=False)),
            )
        return result

    def _next_sequence(self) -> int:
        with self._connect() as db:
            row = db.execute("SELECT COALESCE(MAX(sequence),0)+1 AS n FROM assessments").fetchone()
            return int(row["n"])

    def history(self, hypothesis_id: Optional[str] = None) -> list[dict]:
        with self._connect() as db:
            if hypothesis_id is None:
                rows = db.execute("SELECT payload FROM assessments ORDER BY sequence").fetchall()
            else:
                rows = db.execute(
                    "SELECT payload FROM assessments WHERE hypothesis_id=? ORDER BY sequence",
                    (hypothesis_id,),
                ).fetchall()
        return [json.loads(row["payload"]) for row in rows]
