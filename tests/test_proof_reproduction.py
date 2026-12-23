import hashlib
import pytest
from imia import proof_reproduction as m


def test_axiom_reports():
    assert m.parse_axioms("'x' does not depend on any axioms") == set()
    assert m.parse_axioms("'x' depends on axioms: [propext, Classical.choice]") == {"propext", "Classical.choice"}
    with pytest.raises(ValueError):
        m.parse_axioms("no report")


@pytest.mark.parametrize("status,report,gate", [
    ("LEAN_ACCEPTED", "'x' depends on axioms: [propext]", "REVIEW_REQUIRED"),
    ("LEAN_ACCEPTED", "'x' depends on axioms: [sorryAx]", "BLOCKED"),
    ("LEAN_ACCEPTED", "'x' depends on axioms: [unexpected]", "BLOCKED"),
    ("LEAN_REJECTED", None, "BLOCKED"),
])
def test_gate(tmp_path, monkeypatch, status, report, gate):
    p = tmp_path / "root.lean"
    p.write_text("example : True := True.intro")
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    monkeypatch.setattr(m, "verify_sublemma", lambda *a, **kw: {
        "status": status, "source_sha256": digest, "axiom_report_line": report})
    result = m.reproduce(source_path=p, project_dir=tmp_path,
        reviewed_specification={"source_sha256": digest}, original_source_sha256=digest,
        allowed_axioms=["propext"], environment_manifest={"environment_id": "test",
        "lean_version": "test", "dependency_lock_sha256": "0"*64, "operator": "test"})
    assert result["gate"] == gate
    assert not result["claim_promoted"]
    assert not result["independence_verified"]


def test_changed_source(tmp_path):
    p = tmp_path / "root.lean"
    p.write_text("changed")
    with pytest.raises(ValueError, match="differs"):
        m.reproduce(source_path=p, project_dir=tmp_path,
            reviewed_specification={"source_sha256": "0"*64},
            original_source_sha256="0"*64, allowed_axioms=[],
            environment_manifest={"environment_id":"test","lean_version":"test",
            "dependency_lock_sha256":"0"*64,"operator":"test"})
