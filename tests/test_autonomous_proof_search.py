from imia.autonomous_proof_search import (
    AutonomousProofSearchEngine, LemmaCandidate, ProofSearchProblem,
    ProofStrategy, ProofSubgoal,
)
from imia.lean_runner import LeanRun
import pytest


def problem(**overrides):
    values = dict(
        problem_id="P-1", hypothesis_id="H-1", theorem_name="demo",
        theorem_statement="True", theorem_prefix=b"theorem demo : True := ",
        assumptions=(), lean_executable="lean", lean_version="4.37.1",
        mathlib_revision="pinned", execution_id_prefix="exec",
        verifier_id="verifier-a", environment_id="env-a",
        subgoals=(ProofSubgoal("sg1", "show True"),),
        lemma_candidates=(LemmaCandidate("L1", "True", b"by trivial"),),
    )
    values.update(overrides)
    return ProofSearchProblem(**values)


def fake_runner(outcomes):
    calls = []
    def run(theorem, candidate, *, executable, timeout_seconds):
        calls.append(candidate)
        outcome = outcomes[len(calls) - 1]
        return LeanRun(
            source_sha256=__import__("hashlib").sha256(theorem + candidate + b"\n").hexdigest(),
            candidate_sha256=__import__("hashlib").sha256(candidate).hexdigest(),
            theorem_sha256=__import__("hashlib").sha256(theorem).hexdigest(),
            returncode=0 if outcome == "pass" else None if outcome == "timeout" else 1,
            stdout="ok" if outcome == "pass" else "",
            stderr="" if outcome == "pass" else "failed",
            timed_out=outcome == "timeout",
        )
    return run, calls


def strategies():
    return (
        ProofStrategy("s1", b"by omega", "Arithmetic automation"),
        ProofStrategy("s2", b"by simp", "Simplification", ("L1",)),
        ProofStrategy("s3", b"by aesop", "Aesop search"),
    )


def test_first_success_stops_search_and_records_candidate():
    runner, calls = fake_runner(["fail", "pass"])
    result = AutonomousProofSearchEngine().search(problem(), strategies(), runner=runner)
    assert result.search_status == "CANDIDATE_COMPILED_REVIEW_AND_REPLAY_REQUIRED"
    assert result.attempted_count == 2
    assert result.attempts[0].status == "REJECTED_BY_LEAN"
    assert result.attempts[1].status == "COMPILED_CANDIDATE"
    assert result.selected_attempt_id == result.attempts[1].attempt_id
    assert len(calls) == 2
    assert result.theorem_verified is False


def test_all_failures_are_preserved():
    runner, _ = fake_runner(["fail", "timeout", "fail"])
    result = AutonomousProofSearchEngine().search(problem(), strategies(), runner=runner)
    assert [x.status for x in result.attempts] == [
        "REJECTED_BY_LEAN", "TIMED_OUT", "REJECTED_BY_LEAN"
    ]
    assert result.search_status == "NO_CANDIDATE_COMPILED"


def test_budget_exhaustion_is_explicit():
    runner, calls = fake_runner(["fail", "fail"])
    result = AutonomousProofSearchEngine().search(
        problem(), strategies(), max_attempts=2, runner=runner
    )
    assert result.search_status == "SEARCH_BUDGET_EXHAUSTED"
    assert result.attempted_count == 2
    assert len(calls) == 2


def test_empty_strategy_set_is_no_candidate():
    result = AutonomousProofSearchEngine().search(problem(), [])
    assert result.search_status == "NO_CANDIDATE_COMPILED"
    assert result.attempted_count == 0


def test_rejects_duplicate_strategy_ids():
    s = ProofStrategy("same", b"by trivial", "one")
    with pytest.raises(ValueError, match="unique"):
        AutonomousProofSearchEngine().search(problem(), [s, s])


def test_rejects_unknown_lemma_reference():
    s = ProofStrategy("s1", b"by simp", "uses missing lemma", ("missing",))
    with pytest.raises(ValueError, match="unknown lemma"):
        AutonomousProofSearchEngine().search(problem(), [s])


def test_rejects_unknown_subgoal_dependency():
    p = problem(subgoals=(ProofSubgoal("sg1", "True", ("missing",)),))
    with pytest.raises(ValueError, match="unknown subgoal"):
        AutonomousProofSearchEngine().search(p, [])


def test_rejects_invalid_attempt_budget():
    with pytest.raises(ValueError, match="positive integer"):
        AutonomousProofSearchEngine().search(problem(), [], max_attempts=0)


def test_attempts_bind_exact_candidate_and_toolchain():
    runner, _ = fake_runner(["pass"])
    result = AutonomousProofSearchEngine().search(problem(), strategies(), runner=runner)
    attempt = result.attempts[0]
    import hashlib
    assert attempt.candidate_sha256 == hashlib.sha256(b"by omega").hexdigest()
    assert attempt.theorem_prefix_sha256 == hashlib.sha256(problem().theorem_prefix).hexdigest()
    assert attempt.lean_version == "4.37.1"
    assert attempt.mathlib_revision == "pinned"


def test_search_preserves_explicit_subgoal_and_lemma_digests():
    result = AutonomousProofSearchEngine().search(problem(), [])
    assert len(result.subgoal_plan_digest) == 64
    assert len(result.lemma_catalog_digest) == 64


def test_compiled_candidate_is_not_theorem_acceptance():
    runner, _ = fake_runner(["pass"])
    result = AutonomousProofSearchEngine().search(problem(), strategies(), runner=runner)
    assert result.search_status.endswith("REQUIRED")
    assert all(not x.theorem_verified for x in result.attempts)
    assert result.theorem_verified is False


def test_strategy_limit_does_not_run_unbounded_candidates():
    runner, calls = fake_runner(["fail", "fail"])
    result = AutonomousProofSearchEngine().search(
        problem(), strategies(), max_attempts=2, runner=runner
    )
    assert len(calls) == 2
    assert result.search_status == "SEARCH_BUDGET_EXHAUSTED"


def test_runner_failure_retains_stdout_stderr_and_return_code():
    runner, _ = fake_runner(["fail"])
    result = AutonomousProofSearchEngine().search(problem(), strategies(), runner=runner)
    attempt = result.attempts[0]
    assert attempt.returncode == 1
    assert attempt.stderr == "failed"
    assert attempt.stdout == ""
