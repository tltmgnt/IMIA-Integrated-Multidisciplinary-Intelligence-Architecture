from dataclasses import replace
from hashlib import sha256
from imia.execution_correspondence import (
    ExecutionBinding, assess_execution_binding, assess_execution_correspondence_graph)
from imia.artifact_binding import ArtifactBundle
from imia.assumption_closure import Assumption
from imia.execution_attestation import ExecutionStatement
from imia.verification_provenance import VerificationProvenance
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.theorem_correspondence import TheoremCorrespondence


def digest(b):
    return sha256(b).hexdigest()


def fixture():
    source, candidate, theorem, result = b"source", b"candidate", b"theorem", b"result"
    p = VerificationProvenance(digest(candidate), digest(theorem), "lean",
                               digest(b"deps"), "env", "run")
    execution = ExecutionStatement(p, ("root",), (Assumption("root"),),
                                   digest(result), "success")
    formal = StatementStructure("formal", (), (), ())
    original = StatementStructure("claim", (), (), ())
    bundle = ArtifactBundle("a", source, candidate, theorem, result, formal, execution)
    item = Obligation("a", "p", "claim", digest(source), ())
    reviews = ReviewRegistry()
    reviews.append(SemanticReview("a", original, formal, "reviewer", "Checked", "ACCEPTED"))
    record = TheoremCorrespondence("a", digest(source), formal, digest(theorem),
                                   digest(candidate), "reviewer", "Checked", "ACCEPTED")
    binding = ExecutionBinding("a", "run", "env", "lean", digest(b"deps"), digest(result))
    return item, bundle, {"a": (original, formal)}, reviews, record, binding


def test_matching_graph_not_proof():
    item, bundle, statements, reviews, record, binding = fixture()
    args = ([item], "a", reviews, statements, {"a": bundle}, frozenset({"root"}), {"a": record})
    assert not assess_execution_correspondence_graph(*args, {}).review_ready
    r = assess_execution_correspondence_graph(*args, {"a": binding})
    assert r.review_ready and r.proof_validity == "NOT_ASSESSED"
    assert item.state == State.OPEN


def test_mismatched_execution_metadata():
    _, bundle, _, _, _, binding = fixture()
    for field in ("obligation_id", "run_id", "environment_id", "toolchain",
                  "dependency_sha256", "result_sha256"):
        r = assess_execution_binding(replace(binding, **{field: "other"}), bundle,
                                     obligation_id="a")
        assert not r.consistent


def test_result_substitution():
    _, bundle, _, _, _, binding = fixture()
    r = assess_execution_binding(binding, replace(bundle, result=b"other"), obligation_id="a")
    assert not r.consistent and "result digest mismatch" in r.errors


def test_candidate_substitution_blocks_graph():
    item, bundle, statements, reviews, record, binding = fixture()
    r = assess_execution_correspondence_graph([item], "a", reviews, statements,
        {"a": replace(bundle, candidate=b"other")}, frozenset({"root"}),
        {"a": record}, {"a": binding})
    assert not r.review_ready


def test_missing_transitive_execution():
    item, bundle, statements, reviews, record, binding = fixture()
    item.dependencies = ("b",)
    other = Obligation("b", "p", "other", item.source_sha256, ())
    original = StatementStructure("other", (), (), ())
    statements["b"] = (original, bundle.formal)
    reviews.append(SemanticReview("b", original, bundle.formal, "reviewer", "Checked", "ACCEPTED"))
    r = assess_execution_correspondence_graph([item, other], "a", reviews, statements,
        {"a": bundle, "b": replace(bundle, obligation_id="b")}, frozenset({"root"}),
        {"a": record, "b": replace(record, obligation_id="b")}, {"a": binding})
    assert not r.review_ready
    assert any(x.obligation_id == "b" and not x.consistent for x in r.executions)
