import pytest
from imia.alr_independent_reproduction import ALRReproductionError, assess_independent_reproduction

def _run(run_id, operator, env, output="e"*64):
    return {"run_id":run_id,"operator_id":operator,"environment_digest":env*64,
            "source_commit":"a"*40,"input_digest":"b"*64,"output_digest":output,
            "command_digest":"c"*64,"toolchain_digest":"d"*64,
            "raw_output_locator":f"artifact://{run_id}/output.json","completed":True}

def test_independent_matching_runs_reproduce():
    result = assess_independent_reproduction(primary_run=_run("r1","op1","1"),
        independent_run=_run("r2","op2","2"), required_input_digest="b"*64,
        required_source_commit="a"*40)
    assert result["status"] == "REPRODUCED"
    assert result["independence"]["distinct_operators"] is True
    assert result["scientific_truth_established"] is False

def test_same_operator_is_not_independent():
    with pytest.raises(ALRReproductionError):
        assess_independent_reproduction(primary_run=_run("r1","op1","1"),
            independent_run=_run("r2","op1","2"), required_input_digest="b"*64,
            required_source_commit="a"*40)

def test_same_environment_is_not_independent():
    with pytest.raises(ALRReproductionError):
        assess_independent_reproduction(primary_run=_run("r1","op1","1"),
            independent_run=_run("r2","op2","1"), required_input_digest="b"*64,
            required_source_commit="a"*40)

def test_output_mismatch_is_not_reproduced():
    result = assess_independent_reproduction(primary_run=_run("r1","op1","1"),
        independent_run=_run("r2","op2","2","f"*64), required_input_digest="b"*64,
        required_source_commit="a"*40)
    assert result["status"] == "NOT_REPRODUCED"
    assert result["reason"] == "OUTPUT_DIGEST_MISMATCH"

def test_wrong_input_digest_rejected():
    with pytest.raises(ALRReproductionError):
        assess_independent_reproduction(primary_run=_run("r1","op1","1"),
            independent_run=_run("r2","op2","2"), required_input_digest="9"*64,
            required_source_commit="a"*40)
