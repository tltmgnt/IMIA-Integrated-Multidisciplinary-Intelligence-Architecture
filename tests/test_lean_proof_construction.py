import pytest
from hashlib import sha256
from imia.lean_runner import LeanRun
from imia.lean_proof_construction import LeanProofConstructionEngine

THEOREM=b"theorem sample : True := "
CANDIDATE=b"by trivial"
STATEMENT="True"
ASSUMPTIONS=("classical logic",)
def make_run(theorem=THEOREM,candidate=CANDIDATE,code=0):
    h=lambda b: sha256(b).hexdigest()
    return LeanRun(h(theorem+candidate+b"\n"),h(candidate),h(theorem),code,
                   "Lean output" if code==0 else "", "" if code==0 else "failed", False)
def execute(runner=None):
    args=dict(artifact_id="artifact-1",hypothesis_id="H-1",theorem_name="sample",
      theorem_statement=STATEMENT,assumptions=ASSUMPTIONS,theorem_prefix=THEOREM,
      candidate=CANDIDATE,executable="lean",lean_version="Lean 4.37.1",
      mathlib_revision="v4.37.1",execution_id="exec-1",verifier_id="verifier-A",
      environment_id="env-A")
    if runner: args["runner"]=runner
    return LeanProofConstructionEngine().execute_candidate(**args)
def replay(original, run=None, **overrides):
    args=dict(replay_execution_id="exec-2",replay_verifier_id="verifier-B",
      replay_environment_id="env-B",theorem_prefix=THEOREM,candidate=CANDIDATE,
      statement=STATEMENT,assumptions=ASSUMPTIONS,lean_version="Lean 4.37.1",
      mathlib_revision="v4.37.1")
    args.update(overrides)
    return LeanProofConstructionEngine().verify_independent_replay(original,
       run or make_run(),**args)

def test_success_is_formal_check_not_theorem_acceptance():
    r=execute(lambda *a,**k:make_run())
    assert r.formal_check_status=="FORMAL_CHECK_PASSED" and not r.theorem_verified
def test_failed_lean_is_retained():
    r=execute(lambda *a,**k:make_run(code=1))
    assert r.formal_check_status=="FORMAL_CHECK_FAILED"
def test_timeout_is_distinguished():
    run=LeanRun("0"*64,"1"*64,"2"*64,None,"","timeout",True)
    r=execute(lambda *a,**k:run)
    assert r.formal_check_status=="FORMAL_CHECK_TIMED_OUT"
def test_missing_toolchain_metadata_rejected():
    with pytest.raises(ValueError,match="lean_version"):
        LeanProofConstructionEngine().execute_candidate(artifact_id="a",hypothesis_id="h",
          theorem_name="t",theorem_statement="True",assumptions=(),theorem_prefix=THEOREM,
          candidate=CANDIDATE,executable="lean",lean_version="",mathlib_revision="m",
          execution_id="e",verifier_id="v",environment_id="env")
def test_empty_candidate_rejected():
    with pytest.raises(ValueError,match="candidate"):
        LeanProofConstructionEngine().execute_candidate(artifact_id="a",hypothesis_id="h",
          theorem_name="t",theorem_statement="True",assumptions=(),theorem_prefix=THEOREM,
          candidate=b"",executable="lean",lean_version="v",mathlib_revision="m",
          execution_id="e",verifier_id="v",environment_id="env")
def test_distinct_replay_matches_and_requires_review():
    original=execute()
    result=replay(original)
    assert result.replay_status=="REPLAY_MATCHED_REVIEW_REQUIRED"
    assert result.source_match and result.statement_match and result.toolchain_match
    assert not result.theorem_verified
def test_replay_requires_distinct_execution_id():
    original=execute()
    with pytest.raises(ValueError,match="execution_id"):
        replay(original,replay_execution_id="exec-1")
def test_replay_requires_distinct_verifier_id():
    original=execute()
    with pytest.raises(ValueError,match="verifier_id"):
        replay(original,replay_verifier_id="verifier-A")
def test_changed_candidate_fails_replay():
    original=execute()
    result=replay(original,make_run(candidate=b"by omega"),candidate=b"by omega")
    assert result.replay_status=="REPLAY_MISMATCH_OR_FAILURE"
    assert not result.source_match
def test_changed_statement_fails_replay():
    original=execute()
    result=replay(original,statement="False")
    assert not result.statement_match
def test_changed_assumptions_fails_replay():
    original=execute()
    result=replay(original,assumptions=("choice",))
    assert not result.statement_match
def test_changed_toolchain_fails_replay():
    original=execute()
    result=replay(original,lean_version="Lean 4.38.0")
    assert not result.toolchain_match
def test_unsuccessful_replay_fails():
    original=execute()
    result=replay(original,make_run(code=1))
    assert result.replay_status=="REPLAY_MISMATCH_OR_FAILURE"
