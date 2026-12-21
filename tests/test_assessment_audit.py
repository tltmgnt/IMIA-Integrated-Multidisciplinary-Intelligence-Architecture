import pytest
from imia.evidence import EvidenceRecord
from imia.evidence_assessment import Assessment
from imia.assessment_audit import build_audit, replay_audit, save_audit, load_audit


def sample():
    e = EvidenceRecord("e1", "s1", "local:1", "measurement",
                       "2026-01-01T00:00:00Z", "manual")
    a = Assessment("c1", "e1", "reviewer", "supports", "reason")
    return build_audit("c1", "claim", "author", [e], [a],
                       "supported", "reviewer", "reviewed")


def test_roundtrip(tmp_path):
    bundle, controller = sample()
    path = tmp_path / "audit.json"
    save_audit(path, bundle)
    loaded, replayed = load_audit(path)
    assert loaded == bundle
    assert replayed.history() == controller.history()
    assert replayed.claim("c1")["status"] == "supported"


@pytest.mark.parametrize("field", ["result", "events"])
def test_modified_derived_data_rejected(field):
    bundle, _ = sample()
    if field == "result":
        bundle[field]["status"] = "contested"
    else:
        bundle[field][-1]["rationale"] = "changed"
    with pytest.raises(ValueError):
        replay_audit(bundle)


def test_invalid_schema_and_support():
    bundle, _ = sample()
    bundle["schema_version"] = 2
    with pytest.raises(ValueError):
        replay_audit(bundle)
    bundle, _ = sample()
    bundle["assessments"] = []
    with pytest.raises(ValueError):
        replay_audit(bundle)
