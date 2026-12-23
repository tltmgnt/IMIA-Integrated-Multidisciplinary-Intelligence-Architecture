import pytest
from imia.evidence_registry import Registry, Experiment
from imia.reproduction_assurance import reproduce


@pytest.fixture
def registry(tmp_path):
    r = Registry(str(tmp_path / "evidence.sqlite"))
    r.add(Experiment("original", "sum", "1", "[1,2]", "3", "integer sum"))
    yield r
    r.close()


def test_agreement(registry):
    def executor(method, version, inputs, scope):
        assert (method, version, inputs, scope) == ("sum", "1", "[1,2]", "integer sum")
        return "3"
    result = reproduce(registry, "original", "repeat", "A", "B", executor)
    assert result.status == "REPRODUCED_WITHIN_SCOPE"
    assert registry.get("repeat").parent == "original"


def test_disagreement(registry):
    result = reproduce(registry, "original", "repeat", "A", "B", lambda *args: "4")
    assert result.status == "CONFLICT_REQUIRES_REVIEW"


def test_same_executor_rejected(registry):
    with pytest.raises(ValueError):
        reproduce(registry, "original", "repeat", "A", "A", lambda *args: "3")
    with pytest.raises(KeyError):
        registry.get("repeat")


def test_failure_does_not_record_success(registry):
    def fail(*args):
        raise RuntimeError("execution failed")
    with pytest.raises(RuntimeError):
        reproduce(registry, "original", "repeat", "A", "B", fail)
    with pytest.raises(KeyError):
        registry.get("repeat")


def test_empty_output_rejected(registry):
    with pytest.raises(ValueError):
        reproduce(registry, "original", "repeat", "A", "B", lambda *args: "")
    with pytest.raises(KeyError):
        registry.get("repeat")
