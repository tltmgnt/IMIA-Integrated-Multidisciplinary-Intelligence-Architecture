from imia.hypothesis_testing_engine import (
    MathematicalHypothesisTestingEngine, MathematicalStatement,
)

def hypothesis():
    return {
        "hypothesis_id": "H-SHARED-test",
        "statement": "Investigate a repeated synthetic pattern.",
        "status": "PROPOSED",
        "basis": {"evidence_ids": ["ev-a", "ev-b"]},
    }

def statement():
    return MathematicalStatement(
        predicate="x * x >= 0",
        variables=("x",),
        quantifiers=("forall",),
        assumptions=("x is an integer",),
        domain={"kind": "integers", "tested_subset": [-2, -1, 0, 1, 2]},
        conclusion="For every integer x, x squared is nonnegative.",
    )

def test_prepare_creates_explicit_open_proof_obligations():
    result = MathematicalHypothesisTestingEngine().prepare(hypothesis(), statement())
    assert len(result.proof_obligations) == 6
    assert {item.kind for item in result.proof_obligations} >= {
        "DEFINITIONAL_PRECISION", "ASSUMPTION_AUDIT", "DOMAIN_JUSTIFICATION",
        "COUNTEREXAMPLE_SEARCH", "FORMAL_PROOF", "INDEPENDENT_VERIFICATION",
    }
    assert all(item.status == "OPEN" for item in result.proof_obligations)
    assert result.theorem_verified is False

def test_statement_requires_quantifier_for_each_variable():
    bad = MathematicalStatement("x > 0", ("x",), (), (), {"kind": "finite"}, "x is positive")
    try:
        MathematicalHypothesisTestingEngine().prepare(hypothesis(), bad)
    except ValueError as exc:
        assert "quantifier" in str(exc)
    else:
        raise AssertionError("invalid statement accepted")

def test_only_proposed_hypotheses_are_accepted():
    item = hypothesis()
    item["status"] = "SUPPORTED"
    try:
        MathematicalHypothesisTestingEngine().prepare(item, statement())
    except ValueError as exc:
        assert "PROPOSED" in str(exc)
    else:
        raise AssertionError("non-proposed hypothesis accepted")

def test_missing_evidence_basis_is_rejected():
    item = hypothesis()
    item["basis"] = {"evidence_ids": []}
    try:
        MathematicalHypothesisTestingEngine().prepare(item, statement())
    except ValueError as exc:
        assert "evidence_ids" in str(exc)
    else:
        raise AssertionError("evidence-free hypothesis accepted")

def test_finite_search_finds_counterexample_with_bounded_label():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    report = engine.search_finite_domain(prepared, [{"x": -1}, {"x": 0}, {"x": 1}],
                                         lambda item: item["x"] >= 0)
    assert report.outcome == "REFUTED_WITHIN_DECLARED_DOMAIN"
    assert report.tested_count == 3
    assert report.counterexamples == ({"x": -1},)

def test_no_counterexample_is_not_a_proof():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    report = engine.search_finite_domain(prepared, [{"x": -1}, {"x": 0}, {"x": 1}],
                                         lambda item: item["x"] ** 2 >= 0)
    assert report.outcome == "NO_COUNTEREXAMPLE_FOUND_WITHIN_DECLARED_DOMAIN"
    assert "does not prove" in report.limitations[1]

def test_empty_domain_search_is_bounded_not_proof():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    report = engine.search_finite_domain(prepared, [], lambda item: True)
    assert report.tested_count == 0
    assert report.outcome == "NO_COUNTEREXAMPLE_FOUND_WITHIN_DECLARED_DOMAIN"

def test_predicate_exception_is_inconclusive():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    def broken(_):
        raise RuntimeError("solver unavailable")
    report = engine.search_finite_domain(prepared, [{"x": 1}], broken)
    assert report.outcome == "INCONCLUSIVE"
    assert report.tested_count == 0

def test_non_boolean_predicate_is_inconclusive():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    report = engine.search_finite_domain(prepared, [{"x": 1}], lambda _: 1)
    assert report.outcome == "INCONCLUSIVE"

def test_report_cannot_be_attached_to_another_hypothesis():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    report = engine.search_finite_domain(prepared, [], lambda _: True)
    other = dict(hypothesis(), hypothesis_id="H-OTHER")
    other_prepared = engine.prepare(other, statement())
    try:
        engine.attach_counterexample_report(other_prepared, report)
    except ValueError as exc:
        assert "different hypothesis" in str(exc)
    else:
        raise AssertionError("mismatched report accepted")

def test_formal_source_is_retained_but_not_trusted_as_verified():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    result = engine.record_formal_artifact(prepared, {
        "artifact_id": "lean-source-1", "content": "theorem sample : True := by trivial",
        "checker_status": "PASSED",
    })
    assert result.formal_proof_status == "ARTIFACT_RETAINED_VERIFICATION_REQUIRED"
    assert result.theorem_verified is False

def test_invalid_formal_artifact_is_rejected():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    try:
        engine.record_formal_artifact(prepared, {"artifact_id": "x", "content": "proof"})
    except ValueError as exc:
        assert "checker_status" in str(exc)
    else:
        raise AssertionError("unqualified artifact accepted")

def test_claim_status_is_not_mutated():
    engine = MathematicalHypothesisTestingEngine()
    prepared = engine.prepare(hypothesis(), statement())
    report = engine.search_finite_domain(prepared, [{"x": 1}], lambda _: True)
    updated = engine.attach_counterexample_report(prepared, report)
    assert updated.theorem_verified is False
    assert prepared.source_status == "PROPOSED"
