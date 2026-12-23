import hashlib
import json
import pytest
from imia.lemma_composition import compose_term, verify_composition


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def fixture():
    prop = "True"
    ph = hashlib.sha256(prop.encode()).hexdigest()
    e = {"root_goal_id": "root", "accepted_evidence": {"a": "evidence"},
         "results": [
             {"goal_id": "a", "status": "CANDIDATE_ACCEPTED_BY_LEAN",
              "proposition_sha256": ph, "depends_on": [],
              "search": {"search_evidence_sha256": "evidence"}},
             {"goal_id": "root", "proposition_sha256": ph, "depends_on": ["a"]}]}
    e["execution_sha256"] = h(e)
    return e, [{"goal_id": "a", "name": "lemmaA", "proposition": prop,
                "proof_term": "True.intro"}]


def test_composition():
    e, ls = fixture()
    result = compose_term(execution=e, lemmas=ls, root_term="lemmaA")
    assert "have lemmaA : True := True.intro" in result["proof_term"]
    assert result["proof_term"].endswith("exact lemmaA")


def test_tamper():
    e, ls = fixture()
    e["root_goal_id"] = "other"
    with pytest.raises(ValueError, match="digest"):
        compose_term(execution=e, lemmas=ls, root_term="lemmaA")


def test_wrong_proposition():
    e, ls = fixture()
    ls[0]["proposition"] = "False"
    with pytest.raises(ValueError, match="matching"):
        compose_term(execution=e, lemmas=ls, root_term="lemmaA")


def test_missing_dependency():
    e, ls = fixture()
    with pytest.raises(ValueError):
        compose_term(execution=e, lemmas=[], root_term="True.intro")


def test_duplicate():
    e, ls = fixture()
    with pytest.raises(ValueError, match="duplicate"):
        compose_term(execution=e, lemmas=ls+ls, root_term="lemmaA")


def test_wrong_root():
    e, ls = fixture()
    with pytest.raises(ValueError, match="root proposition"):
        verify_composition(execution=e, lemmas=ls, root_term="lemmaA",
                           candidate={}, theorem_name="root", lean_proposition="False",
                           reviewed_specification={}, project_dir=".",
                           artifact_relative_path="Root.lean")
