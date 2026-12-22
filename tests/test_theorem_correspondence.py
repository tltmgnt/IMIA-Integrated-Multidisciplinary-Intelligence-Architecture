from dataclasses import replace
from hashlib import sha256
from imia.artifact_binding import ArtifactBundle
from imia.assumption_closure import Assumption
from imia.execution_attestation import ExecutionStatement
from imia.verification_provenance import VerificationProvenance
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.theorem_correspondence import (
    TheoremCorrespondence, assess_correspondence, assess_correspondence_graph)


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
    return item, bundle, {"a": (original, formal)}, reviews, record


def check(item, bundle, record):
    return assess_correspondence(record, bundle, obligation_id=item.id,
        source_sha256=item.source_sha256, formal=bundle.formal)


def test_matching_review_not_proof():
    item, bundle, _, _, record = fixture()
    r = check(item, bundle, record)
    assert r.consistent and r.proof_validity == "NOT_ASSESSED"


def test_substitutions():
    item, bundle, _, _, record = fixture()
    for field in ("theorem", "candidate", "source"):
        assert not check(item, replace(bundle, **{field: b"other"}), record).consistent
    assert not check(item, bundle, replace(record, obligation_id="b")).consistent
    assert not check(item, bundle, replace(record, decision="REJECTED")).consistent
    assert not check(item, bundle, replace(record, rationale="")).consistent


def test_graph_requires_review_and_preserves_state():
    item, bundle, statements, reviews, record = fixture()
    args = ([item], "a", reviews, statements, {"a": bundle}, frozenset({"root"}))
    assert not assess_correspondence_graph(*args, {}).review_ready
    r = assess_correspondence_graph(*args, {"a": record})
    assert r.review_ready and r.proof_validity == "NOT_ASSESSED"
    assert item.state == State.OPEN


def test_transitive_review_required():
    item, bundle, statements, reviews, record = fixture()
    item.dependencies = ("b",)
    other = Obligation("b", "p", "other", item.source_sha256, ())
    original = StatementStructure("other", (), (), ())
    statements["b"] = (original, bundle.formal)
    reviews.append(SemanticReview("b", original, bundle.formal, "reviewer", "Checked", "ACCEPTED"))
    r = assess_correspondence_graph([item, other], "a", reviews, statements,
        {"a": bundle, "b": replace(bundle, obligation_id="b")}, frozenset({"root"}),
        {"a": record})
    assert not r.review_ready
    assert any(x.obligation_id == "b" and not x.consistent for x in r.correspondence)
