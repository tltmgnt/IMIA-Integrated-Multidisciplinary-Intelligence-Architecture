from dataclasses import replace
from hashlib import sha256
from imia.artifact_binding import ArtifactBundle, assess_artifacts, assess_artifact_graph
from imia.assumption_closure import Assumption
from imia.execution_attestation import ExecutionStatement
from imia.verification_provenance import VerificationProvenance
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry


def digest(b):
    return sha256(b).hexdigest()


def fixture():
    source, candidate, theorem, result = b"source", b"candidate", b"theorem", b"result"
    p = VerificationProvenance(digest(candidate), digest(theorem), "lean",
                               digest(b"deps"), "env", "run")
    statement = ExecutionStatement(p, ("root",), (Assumption("root"),),
                                   digest(result), "success")
    formal = StatementStructure("formal", (), (), ())
    bundle = ArtifactBundle("a", source, candidate, theorem, result, formal, statement)
    item = Obligation("a", "p", "claim", digest(source), ())
    original = StatementStructure("claim", (), (), ())
    reviews = ReviewRegistry()
    reviews.append(SemanticReview("a", original, formal, "reviewer", "Checked", "ACCEPTED"))
    return item, bundle, {"a": (original, formal)}, reviews


def assess(item, bundle):
    return assess_artifacts(bundle, obligation_id=item.id, source_sha256=item.source_sha256,
                            formal=bundle.formal, trusted_assumptions=frozenset({"root"}))


def test_matching_bytes_are_not_proof():
    item, bundle, _, _ = fixture()
    r = assess(item, bundle)
    assert r.binding_consistent and r.proof_validity == "NOT_ASSESSED"
    assert item.state == State.OPEN


def test_substituted_artifacts():
    item, bundle, _, _ = fixture()
    for field in ("source", "candidate", "theorem", "result"):
        r = assess(item, replace(bundle, **{field: b"changed"}))
        assert not r.binding_consistent
        assert any(field in error for error in r.errors)


def test_graph_requires_bundle_and_preserves_state():
    item, bundle, statements, reviews = fixture()
    trusted = frozenset({"root"})
    r = assess_artifact_graph([item], "a", reviews, statements, {"a": bundle}, trusted)
    assert r.review_ready and r.proof_validity == "NOT_ASSESSED"
    assert item.state == State.OPEN
    r = assess_artifact_graph([item], "a", reviews, statements, {}, trusted)
    assert not r.review_ready and r.artifact_statuses == (("a", "MISSING"),)


def test_wrong_obligation_and_untrusted_assumption():
    item, bundle, statements, reviews = fixture()
    r = assess_artifact_graph([item], "a", reviews, statements,
                              {"a": replace(bundle, obligation_id="b")}, frozenset({"root"}))
    assert not r.review_ready and "a: obligation mismatch" in r.errors
    r = assess_artifact_graph([item], "a", reviews, statements, {"a": bundle}, frozenset())
    assert not r.review_ready and "a: untrusted: root" in r.errors


def test_transitive_bundle_required():
    item, bundle, statements, reviews = fixture()
    item.dependencies = ("b",)
    other = Obligation("b", "p", "other", item.source_sha256, ())
    original = StatementStructure("other", (), (), ())
    statements["b"] = (original, bundle.formal)
    reviews.append(SemanticReview("b", original, bundle.formal, "reviewer", "Checked", "ACCEPTED"))
    r = assess_artifact_graph([item, other], "a", reviews, statements,
                              {"a": bundle}, frozenset({"root"}))
    assert not r.review_ready and ("b", "MISSING") in r.artifact_statuses
