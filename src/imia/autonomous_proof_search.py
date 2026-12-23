"""Bounded, deterministic Lean proof search with complete attempt provenance.

Search explores caller-declared tactic/lemma candidates only. It does not infer
logical subgoals from prose or claim arbitrary theorem discovery.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Callable, Iterable

from imia.lean_runner import LeanRun, run_lean


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _json_digest(value: object) -> str:
    return _digest(json.dumps(value, sort_keys=True, separators=(",", ":"),
                              ensure_ascii=False, allow_nan=False).encode("utf-8"))


@dataclass(frozen=True)
class LemmaCandidate:
    lemma_id: str
    statement: str
    proof_source: bytes
    dependency_ids: tuple[str, ...] = ()
    provenance: str = "caller_supplied"


@dataclass(frozen=True)
class ProofStrategy:
    strategy_id: str
    candidate_source: bytes
    description: str
    lemma_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProofSubgoal:
    """An explicit user/model-declared subgoal, not an inferred theorem fragment."""
    subgoal_id: str
    statement: str
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProofSearchProblem:
    problem_id: str
    hypothesis_id: str
    theorem_name: str
    theorem_statement: str
    theorem_prefix: bytes
    assumptions: tuple[str, ...]
    lean_executable: str
    lean_version: str
    mathlib_revision: str
    execution_id_prefix: str
    verifier_id: str
    environment_id: str
    subgoals: tuple[ProofSubgoal, ...] = ()
    lemma_candidates: tuple[LemmaCandidate, ...] = ()


@dataclass(frozen=True)
class ProofSearchAttempt:
    attempt_id: str
    problem_id: str
    hypothesis_id: str
    strategy_id: str
    strategy_description: str
    candidate_sha256: str
    source_sha256: str
    theorem_prefix_sha256: str
    lean_version: str
    mathlib_revision: str
    execution_id: str
    verifier_id: str
    environment_id: str
    returncode: int | None
    stdout: str
    stderr: str
    timed_out: bool
    status: str
    lemma_ids: tuple[str, ...]
    theorem_verified: bool = False


@dataclass(frozen=True)
class ProofSearchResult:
    schema: str
    problem_id: str
    hypothesis_id: str
    attempts: tuple[ProofSearchAttempt, ...]
    search_status: str
    selected_attempt_id: str | None
    attempted_count: int
    budget: int
    subgoal_plan_digest: str
    lemma_catalog_digest: str
    theorem_verified: bool
    limitations: tuple[str, ...]


class AutonomousProofSearchEngine:
    """Try a finite ordered candidate set with strict attempt and timeout budgets."""

    def search(
        self,
        problem: ProofSearchProblem,
        strategies: Iterable[ProofStrategy],
        *,
        max_attempts: int = 12,
        timeout_seconds: float = 30,
        runner: Callable = run_lean,
    ) -> ProofSearchResult:
        self._validate_problem(problem)
        if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if not callable(runner):
            raise TypeError("runner must be callable")

        strategy_list = tuple(strategies)
        seen: set[str] = set()
        for strategy in strategy_list:
            if not isinstance(strategy, ProofStrategy):
                raise TypeError("strategies must contain ProofStrategy values")
            if not strategy.strategy_id.strip() or not strategy.description.strip():
                raise ValueError("strategy identifiers and descriptions are required")
            if not isinstance(strategy.candidate_source, bytes) or not strategy.candidate_source:
                raise ValueError("each candidate_source must be nonempty bytes")
            if strategy.strategy_id in seen:
                raise ValueError("strategy_id values must be unique")
            seen.add(strategy.strategy_id)
            unknown = set(strategy.lemma_ids) - {x.lemma_id for x in problem.lemma_candidates}
            if unknown:
                raise ValueError("strategy references unknown lemma IDs")

        subgoal_digest = _json_digest([
            {"id": s.subgoal_id, "statement": s.statement, "depends_on": list(s.depends_on)}
            for s in problem.subgoals
        ])
        lemma_digest = _json_digest([
            {"id": x.lemma_id, "statement": x.statement,
             "proof_sha256": _digest(x.proof_source),
             "dependencies": list(x.dependency_ids), "provenance": x.provenance}
            for x in problem.lemma_candidates
        ])

        attempts: list[ProofSearchAttempt] = []
        selected: str | None = None
        for index, strategy in enumerate(strategy_list[:max_attempts], start=1):
            run: LeanRun = runner(
                problem.theorem_prefix, strategy.candidate_source,
                executable=problem.lean_executable,
                timeout_seconds=timeout_seconds,
            )
            status = (
                "COMPILED_CANDIDATE" if run.successful else
                "TIMED_OUT" if run.timed_out else "REJECTED_BY_LEAN"
            )
            attempt_id = "PS-" + _json_digest({
                "problem_id": problem.problem_id,
                "strategy_id": strategy.strategy_id,
                "candidate_sha256": run.candidate_sha256,
                "index": index,
            })[:20]
            attempt = ProofSearchAttempt(
                attempt_id=attempt_id,
                problem_id=problem.problem_id,
                hypothesis_id=problem.hypothesis_id,
                strategy_id=strategy.strategy_id,
                strategy_description=strategy.description,
                candidate_sha256=run.candidate_sha256,
                source_sha256=run.source_sha256,
                theorem_prefix_sha256=run.theorem_sha256,
                lean_version=problem.lean_version,
                mathlib_revision=problem.mathlib_revision,
                execution_id=f"{problem.execution_id_prefix}-{index}",
                verifier_id=problem.verifier_id,
                environment_id=problem.environment_id,
                returncode=run.returncode,
                stdout=run.stdout,
                stderr=run.stderr,
                timed_out=run.timed_out,
                status=status,
                lemma_ids=strategy.lemma_ids,
                theorem_verified=False,
            )
            attempts.append(attempt)
            if status == "COMPILED_CANDIDATE":
                selected = attempt_id
                break

        exhausted = len(strategy_list) > max_attempts and len(attempts) == max_attempts
        if selected:
            search_status = "CANDIDATE_COMPILED_REVIEW_AND_REPLAY_REQUIRED"
        elif exhausted:
            search_status = "SEARCH_BUDGET_EXHAUSTED"
        else:
            search_status = "NO_CANDIDATE_COMPILED"
        return ProofSearchResult(
            schema="imia.autonomous-proof-search.v1",
            problem_id=problem.problem_id,
            hypothesis_id=problem.hypothesis_id,
            attempts=tuple(attempts),
            search_status=search_status,
            selected_attempt_id=selected,
            attempted_count=len(attempts),
            budget=max_attempts,
            subgoal_plan_digest=subgoal_digest,
            lemma_catalog_digest=lemma_digest,
            theorem_verified=False,
            limitations=(
                "Search is bounded to the caller-declared ordered candidate strategies.",
                "Subgoals and lemma candidates are explicit inputs; they are not inferred from natural-language statements.",
                "A Lean compilation pass checks the encoded source only and does not establish source-statement fidelity.",
                "Every compiled candidate requires exact-artifact independent replay and mathematical review.",
                "The Lean runner is not a sandbox; execute only trusted source in a controlled environment.",
                "No theorem or claim registry status is changed by this engine.",
            ),
        )

    @staticmethod
    def _validate_problem(problem: ProofSearchProblem) -> None:
        if not isinstance(problem, ProofSearchProblem):
            raise TypeError("problem must be a ProofSearchProblem")
        for name in (
            "problem_id", "hypothesis_id", "theorem_name", "theorem_statement",
            "lean_executable", "lean_version", "mathlib_revision",
            "execution_id_prefix", "verifier_id", "environment_id",
        ):
            value = getattr(problem, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a nonempty string")
        if not isinstance(problem.theorem_prefix, bytes) or not problem.theorem_prefix:
            raise ValueError("theorem_prefix must be nonempty bytes")
        if not isinstance(problem.assumptions, tuple):
            raise ValueError("assumptions must be a tuple")
        if any(not isinstance(x, str) or not x.strip() for x in problem.assumptions):
            raise ValueError("assumptions must contain nonempty strings")
        subgoal_ids = [x.subgoal_id for x in problem.subgoals]
        if len(subgoal_ids) != len(set(subgoal_ids)):
            raise ValueError("subgoal IDs must be unique")
        known = set(subgoal_ids)
        for subgoal in problem.subgoals:
            if not subgoal.subgoal_id.strip() or not subgoal.statement.strip():
                raise ValueError("subgoal IDs and statements are required")
            if set(subgoal.depends_on) - known:
                raise ValueError("subgoal dependency references unknown subgoal")
        lemma_ids = [x.lemma_id for x in problem.lemma_candidates]
        if len(lemma_ids) != len(set(lemma_ids)):
            raise ValueError("lemma IDs must be unique")
        known_lemmas = set(lemma_ids)
        for lemma in problem.lemma_candidates:
            if not lemma.lemma_id.strip() or not lemma.statement.strip():
                raise ValueError("lemma IDs and statements are required")
            if not isinstance(lemma.proof_source, bytes) or not lemma.proof_source:
                raise ValueError("lemma proof_source must be nonempty bytes")
            if set(lemma.dependency_ids) - known_lemmas:
                raise ValueError("lemma dependency references unknown lemma")
