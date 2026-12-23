import subprocess
from unittest.mock import patch
import pytest
from imia.executable_proof_assurance import run_fixture


def test_fixture_classification(tmp_path):
    (tmp_path / "lakefile.lean").touch()
    with patch("imia.executable_proof_assurance.subprocess.run",
               side_effect=[subprocess.CompletedProcess([], 0, "", ""),
                            subprocess.CompletedProcess([], 1, "", "unknown identifier")]):
        r = run_fixture(tmp_path)
    assert r["classification"] == "variant_failed_review_required"
    assert not r["logical_necessity_proven"]
    assert not r["claim_promoted"]
    assert not list(tmp_path.glob("imia50_*.lean"))


def test_timeout(tmp_path):
    (tmp_path / "lakefile.lean").touch()
    with patch("imia.executable_proof_assurance.subprocess.run",
               side_effect=[subprocess.CompletedProcess([], 0, "", ""),
                            subprocess.TimeoutExpired("lean", 1)]):
        assert run_fixture(tmp_path)["classification"] == "inconclusive"


def test_baseline_failure(tmp_path):
    (tmp_path / "lakefile.lean").touch()
    with patch("imia.executable_proof_assurance.subprocess.run",
               return_value=subprocess.CompletedProcess([], 1, "", "error")):
        assert run_fixture(tmp_path)["classification"] == "baseline_not_established"


def test_invalid_timeout(tmp_path):
    with pytest.raises(ValueError):
        run_fixture(tmp_path, 0)
