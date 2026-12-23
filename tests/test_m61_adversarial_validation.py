"""M61 regression tests for adversarial multi-implementation validation."""
import hashlib
import sqlite3
import pytest

from m61_adversarial_validation import (
    AdversarialValidationEngine, Challenge, Implementation, ValidationError,
)


def challenge(cid="baseline", data=b"input", expected=b"expected", category="baseline"):
    return Challenge(cid, category, "explicit fixture with declared expected result",
                     data, hashlib.sha256(expected).hexdigest())


def implementations(left=lambda *_: b"expected", right=lambda *_: b"expected"):
    return [
        Implementation("impl-a", "env-a", left),
        Implementation("impl-b", "env-b", right),
    ]


def test_matching_independent_candidates_pass_but_are_not_promoted(tmp_path):
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as engine:
        report = engine.validate("claim-1", {"scope": "test"},
                                 implementations(), [challenge()])
    assert report.status == "CHALLENGES_PASSED_CANDIDATE"
    assert report.recommendation == "SUBMIT_FOR_INDEPENDENT_HUMAN_REVIEW"
    assert len(report.results) == 2


def test_perturbation_failure_rejects_candidate(tmp_path):
    cases = [challenge(), challenge("perturbed", b"changed", b"changed", "perturbation")]
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as engine:
        report = engine.validate(
            "claim-1", {"scope": "test"},
            implementations(right=lambda data, _: b"wrong" if data == b"changed" else b"expected"),
            cases,
        )
    assert report.status == "ADVERSARIAL_FAILURE"
    assert report.recommendation == "REJECT_OR_INVESTIGATE"


def test_competing_implementations_disagreement_is_reported(tmp_path):
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as engine:
        report = engine.validate(
            "claim-1", {"scope": "test"},
            implementations(right=lambda *_: b"other"), [challenge()],
        )
    assert report.status == "ADVERSARIAL_FAILURE"
    assert report.discrepancies


def test_executor_exception_is_persisted(tmp_path):
    def fail(*_):
        raise RuntimeError("failure")
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as engine:
        report = engine.validate("claim-1", {"scope": "test"},
                                 implementations(right=fail), [challenge()])
        assert report.results[1].status == "FAILED"
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as reopened:
        assert reopened.history("claim-1")[1].status == "FAILED"


def test_duplicate_environment_labels_do_not_claim_independence(tmp_path):
    items = [
        Implementation("impl-a", "same-env", lambda *_: b"expected"),
        Implementation("impl-b", "same-env", lambda *_: b"expected"),
    ]
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as engine:
        report = engine.validate("claim-1", {"scope": "test"}, items, [challenge()])
    assert report.status == "MATCHED_NOT_INDEPENDENT"
    assert report.recommendation == "DO_NOT_CLAIM_INDEPENDENT_REPRODUCTION"


def test_invalid_challenge_rejected_before_execution(tmp_path):
    with AdversarialValidationEngine(tmp_path / "m61.sqlite") as engine:
        with pytest.raises(ValidationError):
            engine.validate("claim-1", {"scope": "test"}, implementations(), [])
        assert engine.history("claim-1") == ()


def test_results_are_append_only(tmp_path):
    path = tmp_path / "m61.sqlite"
    with AdversarialValidationEngine(path) as engine:
        engine.validate("claim-1", {"scope": "test"}, implementations(), [challenge()])
    db = sqlite3.connect(path)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM challenge_results")
    db.close()
