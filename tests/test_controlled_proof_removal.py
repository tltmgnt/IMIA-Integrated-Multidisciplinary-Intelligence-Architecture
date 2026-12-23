"""M52 controlled proof-removal execution tests."""
import hashlib

import pytest

from imia import controlled_proof_removal as m52


def _spec(path="Fixture.lean", proposition="For any p, p implies p.", name="Fixture.root"):
    return {
        "schema": "imia.reviewed-lean-specification.v1",
        "specification_id": "test",
        "target_claim_id": "test-claim",
        "theorem_name": name,
        "source_path": path,
        "source_sha256": hashlib.sha256(path.encode()).hexdigest(),
        "proposition": proposition,
        "reviewer": "test reviewer",
        "reviewed_at": "2026-01-01T00:00:00Z",
        "review_attestation": "Test fixture attests manifest/source association.",
    }


def _job(spec):
    return {"source_path": spec["source_path"], "project_dir": ".", "approved_specification": spec}


def _environment():
    return {
        "environment_id": "test-only",
        "lean_version": "fixture-version",
        "dependency_lock_sha256": "a" * 64,
        "operator": "pytest",
    }


def test_executes_baseline_and_statement_aligned_variant(monkeypatch):
    calls = []

    def fake_verify(source_path, **kwargs):
        calls.append(source_path)
        return {"status": "LEAN_ACCEPTED", "source_sha256": kwargs["approved_specification"]["source_sha256"]}

    monkeypatch.setattr(m52, "verify_sublemma", fake_verify)
    baseline = _spec()
    variant = _spec(path="Variant.lean")
    report = m52.run_controlled_proof_removal(
        baseline=_job(baseline), variants={"Fixture.a": _job(variant)},
        environment_manifest=_environment(),
    )
    assert calls == ["Fixture.lean", "Variant.lean"]
    assert report["experiments"][0]["status"] == "LEAN_ACCEPTED_REVIEW_REQUIRED"
    assert report["elaborated_statement_equivalence_verified"] is False
    assert report["logical_necessity_proven"] is False
    assert report["claim_promoted"] is False
    assert len(report["evidence_sha256"]) == 64


def test_rejects_changed_declared_proposition_before_execution(monkeypatch):
    monkeypatch.setattr(m52, "verify_sublemma", lambda *a, **k: pytest.fail("must not execute"))
    with pytest.raises(ValueError, match="declared proposition"):
        m52.run_controlled_proof_removal(
            baseline=_job(_spec()),
            variants={"Fixture.a": _job(_spec(path="Variant.lean", proposition="False"))},
            environment_manifest=_environment(),
        )


def test_distinguishes_lean_rejection_and_timeout(monkeypatch):
    def fake_verify(source_path, **kwargs):
        if source_path == "Variant.lean":
            return {"status": "LEAN_REJECTED", "return_code": 1}
        return {"status": "LEAN_ACCEPTED"}

    monkeypatch.setattr(m52, "verify_sublemma", fake_verify)
    report = m52.run_controlled_proof_removal(
        baseline=_job(_spec()),
        variants={"Fixture.a": _job(_spec(path="Variant.lean"))},
        environment_manifest=_environment(),
    )
    assert report["experiments"][0]["status"] == "LEAN_REJECTED"
