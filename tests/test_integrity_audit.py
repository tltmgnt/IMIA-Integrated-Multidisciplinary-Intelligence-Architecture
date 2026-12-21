import pytest
from imia.evidence import EvidenceRecord
from imia.evidence_assessment import Assessment
from imia.assessment_audit import build_audit
from imia.integrity_audit import capture_baseline, check_integrity, reopen_if_changed


def sample():
    e = EvidenceRecord("e1", "s1", "local:1", "measurement",
                       "2026-01-01T00:00:00Z", "manual")
    a = Assessment("c1", "e1", "reviewer", "supports", "reason")
    bundle, _ = build_audit("c1", "claim", "author", [e], [a],
                            "supported", "reviewer", "reviewed")
    return e, bundle, capture_baseline(bundle, {"e1": b"original"})


def test_match():
    e, bundle, baseline = sample()
    controller, report = reopen_if_changed(bundle, baseline, {"e1": (e, b"original")}, "monitor")
    assert report["outcomes"] == {"e1": "match"}
    assert not report["reopened"]
    assert controller.claim("c1")["status"] == "supported"


@pytest.mark.parametrize("mode, expected", [("changed", "content_mismatch"),
                                            ("missing", "missing"),
                                            ("metadata", "metadata_mismatch")])
def test_reopen(mode, expected):
    e, bundle, baseline = sample()
    if mode == "metadata":
        e.description = "changed"
    obs = {} if mode == "missing" else {"e1": (e, b"changed" if mode == "changed" else b"original")}
    controller, report = reopen_if_changed(bundle, baseline, obs, "monitor")
    assert report["outcomes"]["e1"] == expected
    assert report["reopened"]
    assert controller.claim("c1")["status"] == "under_review"
    assert bundle["decision"] == "supported"


def test_coverage_and_unknown():
    e, bundle, baseline = sample()
    with pytest.raises(ValueError):
        capture_baseline(bundle, {})
    with pytest.raises(ValueError):
        check_integrity(bundle, {}, {})
    with pytest.raises(ValueError):
        check_integrity(bundle, baseline, {"unknown": (e, b"x")})
    with pytest.raises(ValueError):
        reopen_if_changed(bundle, baseline, {}, "")
