import hashlib

import pytest

from imia.gtp_lean_binding import (
    build_reviewed_lean_binding,
    validate_reviewed_lean_binding,
    verify_reviewed_theorem_binding,
)
from imia.theorem_contract import create_theorem_spec


SOURCE = """import Mathlib
namespace Candidate
theorem add_zero (n : Nat) : n + 0 = n := by simp
end Candidate
"""


def theorem_spec(**overrides):
    values = {
        "theorem_id": "gtp-nat-add-zero",
        "title": "Natural number right identity",
        "domain": "number_theory",
        "statement_text": "For every natural number n, n + 0 = n.",
        "variables": [{"id": "n", "symbol": "n", "type": "Nat", "quantifier": "FORALL"}],
        "assumptions": [{"id": "A-nat", "statement": "n is a natural number."}],
        "proof_obligations": [{"id": "O-main", "statement": "Show n + 0 = n."}],
    }
    values.update(overrides)
    spec = create_theorem_spec(**values)
    spec["statement"]["formalization_status"] = "REVIEWED"
    return spec


def binding(spec=None, source=SOURCE, **overrides):
    args = {
        "source_path": "Candidate.lean",
        "source_text": source,
        "theorem_name": "Candidate.add_zero",
        "imports": ["Mathlib"],
        "reviewer": "reviewer-1",
        "reviewed_at": "2026-12-29T12:00:00Z",
        "review_attestation": "I reviewed the declaration against the exact proposition and assumptions.",
        "specification_id": "GTP-02-REVIEW-001",
    }
    args.update(overrides)
    return build_reviewed_lean_binding(spec or theorem_spec(), **args)


def test_binding_preserves_statement_assumptions_dependencies_and_source_digest():
    spec = theorem_spec()
    manifest = binding(spec)
    assert manifest["proposition"] == spec["statement"]["text"]
    assert manifest["assumptions"] == [{"id": "A-nat", "text": "n is a natural number."}]
    assert manifest["source_sha256"] == hashlib.sha256(SOURCE.encode()).hexdigest()
    assert manifest["claim_promotion"] is False
    assert manifest["proof_registry_mutated"] is False
    assert validate_reviewed_lean_binding(spec, manifest, source_text=SOURCE) == []


def test_requires_reviewed_theorem_statement():
    spec = theorem_spec()
    spec["statement"]["formalization_status"] = "DRAFT"
    with pytest.raises(ValueError, match="REVIEWED"):
        binding(spec)


def test_imports_must_match_source_exactly():
    with pytest.raises(ValueError, match="import declarations"):
        binding(imports=["Mathlib", "Lean"])


def test_empty_import_list_is_valid_when_source_has_no_imports():
    source = """theorem nat_zero : 0 = 0 := by rfl
"""
    manifest = binding(source=source, imports=[])
    assert manifest["imports"] == []
    assert validate_reviewed_lean_binding(theorem_spec(), manifest, source_text=source) == []


def test_review_attestation_is_required():
    with pytest.raises(ValueError, match="review_attestation"):
        binding(review_attestation="reviewed")


def test_invalid_review_timestamp_is_rejected():
    with pytest.raises(ValueError, match="ISO-8601"):
        binding(reviewed_at="yesterday")


def test_tampered_contract_digest_is_rejected():
    spec = theorem_spec()
    manifest = binding(spec)
    manifest["theorem_contract_sha256"] = "0" * 64
    assert any("contract digest mismatch" in e for e in validate_reviewed_lean_binding(
        spec, manifest, source_text=SOURCE
    ))


def test_changed_assumptions_or_dependencies_are_rejected():
    spec = theorem_spec()
    manifest = binding(spec)
    spec["assumptions"][0]["statement"] = "a different assumption"
    assert any("assumption binding mismatch" in e for e in validate_reviewed_lean_binding(
        spec, manifest, source_text=SOURCE
    ))


def test_source_tampering_is_rejected():
    spec = theorem_spec()
    manifest = binding(spec)
    changed = SOURCE + "-- altered\n"
    assert any("source digest mismatch" in e for e in validate_reviewed_lean_binding(
        spec, manifest, source_text=changed
    ))


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("reviewer", "", "reviewer"),
        ("review_attestation", "", "review_attestation"),
        ("reviewed_at", "not-a-date", "ISO-8601"),
        ("theorem_name", "not valid", "theorem_name"),
        ("source_path", "../Candidate.lean", "source_path"),
        ("specification_id", "", "specification_id"),
    ],
)
def test_tampered_review_metadata_is_rejected(field, value, message):
    spec = theorem_spec()
    manifest = binding(spec)
    manifest[field] = value
    assert any(message in error for error in validate_reviewed_lean_binding(
        spec, manifest, source_text=SOURCE
    ))


def test_downgraded_theorem_review_state_is_rejected():
    spec = theorem_spec()
    manifest = binding(spec)
    spec["statement"]["formalization_status"] = "DRAFT"
    assert any("REVIEWED or FORMALIZED" in error for error in validate_reviewed_lean_binding(
        spec, manifest, source_text=SOURCE
    ))


def test_source_path_must_match_project_relative_file(tmp_path, monkeypatch):
    import imia.gtp_lean_binding as module

    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n", encoding="utf-8")
    source = project / "Other.lean"
    source.write_text(SOURCE, encoding="utf-8")
    spec = theorem_spec()
    manifest = binding(spec)
    monkeypatch.setattr(module, "verify_sublemma", lambda *a, **k: pytest.fail("runner called"))
    with pytest.raises(ValueError, match="source path"):
        verify_reviewed_theorem_binding(
            spec, manifest, source_path=source, project_dir=project
        )


def test_verification_delegates_to_guarded_runner_and_never_promotes(tmp_path, monkeypatch):
    import imia.gtp_lean_binding as module

    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n", encoding="utf-8")
    source = project / "Candidate.lean"
    source.write_text(SOURCE, encoding="utf-8")
    spec = theorem_spec()
    manifest = binding(spec)

    def fake_runner(*args, **kwargs):
        return {
            "status": "LEAN_ACCEPTED",
            "target_claim_id": spec["theorem_id"],
            "proof_registry_mutated": False,
            "claim_promoted": False,
        }

    monkeypatch.setattr(module, "verify_sublemma", fake_runner)
    record = verify_reviewed_theorem_binding(
        spec, manifest, source_path=source, project_dir=project
    )
    assert record["status"] == "LEAN_ACCEPTED"
    assert record["statement_fidelity_status"] == "HUMAN_REVIEW_ATTESTED_NOT_MACHINE_PROVED"
    assert record["proof_registry_mutated"] is False
    assert record["claim_promotion"] is False


def test_runner_not_called_when_contract_binding_is_tampered(tmp_path, monkeypatch):
    import imia.gtp_lean_binding as module

    project = tmp_path / "lean"
    project.mkdir()
    source = project / "Candidate.lean"
    source.write_text(SOURCE, encoding="utf-8")
    spec = theorem_spec()
    manifest = binding(spec)
    manifest["proposition"] = "A different proposition."
    monkeypatch.setattr(module, "verify_sublemma", lambda *a, **k: pytest.fail("runner called"))
    with pytest.raises(ValueError, match="proposition"):
        verify_reviewed_theorem_binding(spec, manifest, source_path=source, project_dir=project)
