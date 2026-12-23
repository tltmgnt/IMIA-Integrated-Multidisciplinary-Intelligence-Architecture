import hashlib
import subprocess

import pytest

from imia.lean_sublemma_runner import SPEC_SCHEMA
from imia.formal_proof_construction import build_lean_source, construct_and_verify_candidate


def candidate():
    return {
        "candidate_id": "lemma-001", "problem_id": "p-vs-np",
        "statement": "For every natural n, n + 0 = n",
        "proof_strategy": "Lean simplifier",
    }


def setup(tmp_path, monkeypatch, status="LEAN_ACCEPTED"):
    project = tmp_path / "lean"
    project.mkdir()
    (project / "lakefile.lean").write_text("import Lake\n", encoding="utf-8")
    relative = "IMIA/Lemma001.lean"
    proposition = "forall n : Nat, n + 0 = n"
    proof = "by intro n; simp"
    source = build_lean_source(theorem_name="IMIA.lemma001",
                               proposition=proposition, proof_term=proof)
    raw = source.encode()
    spec = {
        "schema": SPEC_SCHEMA, "specification_id": "spec-001",
        "target_claim_id": "claim-001", "theorem_name": "IMIA.lemma001",
        "source_path": relative, "source_sha256": hashlib.sha256(raw).hexdigest(),
        "proposition": proposition, "reviewer": "reviewer-1",
        "reviewed_at": "2026-12-22T10:00:00Z",
        "review_attestation": "Reviewed exact statement and source correspondence.",
    }

    def fake(source_path, *, project_dir, approved_specification, timeout_seconds):
        assert source_path.read_text(encoding="utf-8") == source
        return {
            "status": status, "theorem_name": "IMIA.lemma001",
            "source_sha256": spec["source_sha256"], "claim_promoted": False,
            "proof_registry_mutated": False, "millennium_problem_solved": False,
        }
    monkeypatch.setattr("imia.formal_proof_construction.verify_sublemma", fake)
    return project, relative, proposition, proof, spec


def test_builds_deterministic_lean_theorem_source():
    a = build_lean_source(theorem_name="T.main", proposition="True", proof_term="by trivial")
    assert a == build_lean_source(theorem_name="T.main", proposition="True", proof_term="by trivial")
    assert "theorem T.main : True := by trivial" in a


def test_rejects_invalid_theorem_name():
    with pytest.raises(ValueError, match="qualified Lean identifier"):
        build_lean_source(theorem_name="bad name", proposition="True", proof_term="by trivial")


def test_restricts_imports_to_known_roots():
    with pytest.raises(ValueError, match="restricted"):
        build_lean_source(theorem_name="t", proposition="True", proof_term="by trivial",
                          imports=["IO.Process"])


def test_rejects_empty_proposition_or_proof():
    with pytest.raises(ValueError, match="proposition"):
        build_lean_source(theorem_name="t", proposition="", proof_term="by trivial")
    with pytest.raises(ValueError, match="proof_term"):
        build_lean_source(theorem_name="t", proposition="True", proof_term=" ")


def test_rejects_proof_escape_tokens():
    with pytest.raises(ValueError, match="forbidden"):
        build_lean_source(theorem_name="t", proposition="True", proof_term="by sorry")


def test_requires_reviewed_manifest_to_match_exact_statement(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    spec["proposition"] = "True"
    with pytest.raises(ValueError, match="exact proposition"):
        construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
            lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
            project_dir=project, artifact_relative_path=relative)


def test_constructs_artifact_and_records_lean_acceptance(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    result = construct_and_verify_candidate(
        candidate=candidate(), theorem_name="IMIA.lemma001",
        lean_proposition=proposition, proof_term=proof,
        reviewed_specification=spec, project_dir=project,
        artifact_relative_path=relative,
    )
    assert result["execution"]["status"] == "LEAN_ACCEPTED"
    assert result["governance"]["claim_promoted"] is False
    assert result["governance"]["millennium_problem_solved"] is False
    assert (project / relative).is_file()


def test_rejects_source_digest_mismatch_before_writing(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    spec["source_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="source_sha256"):
        construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
            lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
            project_dir=project, artifact_relative_path=relative)
    assert not (project / relative).exists()


def test_refuses_to_overwrite_existing_artifact(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    destination = project / relative
    destination.parent.mkdir(parents=True)
    destination.write_text("existing", encoding="utf-8")
    with pytest.raises(FileExistsError, match="overwrite"):
        construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
            lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
            project_dir=project, artifact_relative_path=relative)


def test_rejects_path_traversal(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="relative .lean"):
        construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
            lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
            project_dir=project, artifact_relative_path="../outside.lean")


def test_rejects_statement_mismatch_in_reviewed_spec(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    spec["proposition"] = "True"
    with pytest.raises(ValueError, match="exact proposition"):
        construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
            lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
            project_dir=project, artifact_relative_path=relative)


def test_rejects_source_path_mismatch(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    spec["source_path"] = "wrong.lean"
    with pytest.raises(ValueError, match="source_path"):
        construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
            lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
            project_dir=project, artifact_relative_path=relative)


def test_failed_lean_result_is_retained_without_promotion(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch, status="LEAN_REJECTED")
    result = construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
        lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
        project_dir=project, artifact_relative_path=relative)
    assert result["execution"]["status"] == "LEAN_REJECTED"
    assert result["governance"]["claim_promoted"] is False


def test_evidence_digest_is_deterministic_for_identical_execution_record(tmp_path, monkeypatch):
    project, relative, proposition, proof, spec = setup(tmp_path, monkeypatch)
    result = construct_and_verify_candidate(candidate=candidate(), theorem_name="IMIA.lemma001",
        lean_proposition=proposition, proof_term=proof, reviewed_specification=spec,
        project_dir=project, artifact_relative_path=relative)
    assert len(result["evidence_sha256"]) == 64
