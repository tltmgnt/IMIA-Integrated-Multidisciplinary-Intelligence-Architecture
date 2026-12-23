import pytest
from imia.integrated_assurance import gate, _digest


def report():
    p = {"schema": "imia.integrated-assurance/1.0",
         "claim_promoted": False, "environment": {},
         "execution": {}}
    p["evidence_sha256"] = _digest(p)
    return p


def test_missing_environment():
    assert gate(report()) == "INCOMPLETE_TOOLCHAIN"


def test_tamper_rejected():
    p = report()
    p["claim_promoted"] = True
    with pytest.raises(ValueError):
        gate(p)


def test_promotion_rejected():
    p = report()
    p["claim_promoted"] = True
    p.pop("evidence_sha256")
    p["evidence_sha256"] = _digest(p)
    with pytest.raises(ValueError):
        gate(p)
