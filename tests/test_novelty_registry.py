import pytest

from imia.novelty_registry import Evidence, NoveltyRegistry


COMMIT = "a" * 40


def registry():
    result = NoveltyRegistry()
    result.register_claim(
        "N1", "research-team", "Unified epistemic governance",
        "Governance and provenance systems already exist; test integrated cross-workflow assurance.",
        ["Baseline systems match invalid-promotion and stale-evidence prevention."],
        ["src/imia/tect_controller.py", "src/imia/novelty_registry.py"],
    )
    return result


def add(reg, evidence_id, kind, actor="reviewer", *, commit=COMMIT,
        independent=False, conflict=False):
    reg.add_evidence("N1", Evidence(
        evidence_id, kind, actor, f"artifact://{evidence_id}", commit,
        independent, conflict,
    ))


def advance_to_tested(reg):
    add(reg, "prior", "prior_art", commit="")
    add(reg, "falsifier", "falsifier", commit="")
    reg.transition("N1", "REGISTERED", "owner", "Scope frozen", ["prior", "falsifier"])
    add(reg, "protocol", "protocol", commit="")
    add(reg, "baseline", "baseline", commit="")
    add(reg, "threshold", "acceptance_threshold", commit="")
    reg.transition("N1", "PREREGISTERED", "owner", "Protocol frozen",
                   ["protocol", "baseline", "threshold"])
    add(reg, "implementation", "implementation")
    reg.transition("N1", "IMPLEMENTED", "owner", "Capability exists at exact revision",
                   ["implementation"], commit_sha=COMMIT)
    add(reg, "tests", "test_result")
    reg.transition("N1", "TESTED", "owner", "Exact-head tests recorded", ["tests"],
                   commit_sha=COMMIT)


def advance_to_reviewed(reg):
    advance_to_tested(reg)
    add(reg, "comparison", "comparative_result")
    reg.transition("N1", "EVALUATED", "evaluator", "Held-out comparison completed",
                   ["comparison"], commit_sha=COMMIT)
    add(reg, "reproduction", "reproduction", actor="independent-lab", independent=True)
    reg.transition("N1", "INDEPENDENTLY_REPRODUCED", "independent-lab",
                   "Independent reproduction recorded", ["reproduction"], commit_sha=COMMIT)
    add(reg, "review", "human_review", actor="external-reviewer", conflict=True)
    reg.transition("N1", "HUMAN_REVIEWED", "external-reviewer",
                   "Independent human review recorded", ["review"], commit_sha=COMMIT)


def test_registry_requires_falsifiable_claim_and_unique_id():
    reg = registry()
    with pytest.raises(ValueError):
        reg.register_claim("N2", "owner", "claim", "prior art", [], ["module"])
    with pytest.raises(ValueError):
        reg.register_claim("N1", "owner", "duplicate", "prior art", ["falsifier"], ["module"])


def test_lifecycle_is_sequential_and_requires_preregistration():
    reg = registry()
    with pytest.raises(ValueError):
        reg.transition("N1", "SUPPORTED", "reviewer", "skip", [])
    with pytest.raises(ValueError):
        reg.transition("N1", "PREREGISTERED", "owner", "skip", [])
    assert reg.claim("N1")["state"] == "DRAFT"
    assert reg.history() == ()


def test_implementation_requires_full_commit_and_matching_evidence():
    reg = registry()
    add(reg, "prior", "prior_art", commit="")
    add(reg, "falsifier", "falsifier", commit="")
    reg.transition("N1", "REGISTERED", "owner", "Registered", ["prior", "falsifier"])
    add(reg, "protocol", "protocol", commit="")
    add(reg, "baseline", "baseline", commit="")
    add(reg, "threshold", "acceptance_threshold", commit="")
    reg.transition("N1", "PREREGISTERED", "owner", "Frozen", ["protocol", "baseline", "threshold"])
    add(reg, "implementation", "implementation", commit="b" * 40)
    with pytest.raises(ValueError, match="full 40-character"):
        reg.transition("N1", "IMPLEMENTED", "owner", "Implemented", ["implementation"], commit_sha="bad")
    with pytest.raises(ValueError, match="implementation commit"):
        reg.transition("N1", "IMPLEMENTED", "owner", "Implemented", ["implementation"], commit_sha=COMMIT)
    assert reg.claim("N1")["state"] == "PREREGISTERED"


def test_stale_evidence_is_rejected_without_state_change():
    reg = registry()
    advance_to_tested(reg)
    add(reg, "stale", "comparative_result", commit="b" * 40)
    with pytest.raises(ValueError, match="stale or mismatched"):
        reg.transition("N1", "EVALUATED", "evaluator", "Evaluate", ["stale"], commit_sha=COMMIT)
    assert reg.claim("N1")["state"] == "TESTED"
    assert len(reg.history()) == 4


def test_reproduction_requires_independent_non_owner():
    reg = registry()
    advance_to_tested(reg)
    add(reg, "comparison", "comparative_result")
    reg.transition("N1", "EVALUATED", "evaluator", "Compared", ["comparison"], commit_sha=COMMIT)
    add(reg, "self-repeat", "reproduction", actor="research-team", independent=True)
    with pytest.raises(ValueError, match="independently performed"):
        reg.transition("N1", "INDEPENDENTLY_REPRODUCED", "research-team",
                       "Self reproduction", ["self-repeat"], commit_sha=COMMIT)
    assert reg.claim("N1")["state"] == "EVALUATED"


def test_human_review_requires_external_reviewer_and_conflict_declaration():
    reg = registry()
    advance_to_tested(reg)
    add(reg, "comparison", "comparative_result")
    reg.transition("N1", "EVALUATED", "evaluator", "Compared", ["comparison"], commit_sha=COMMIT)
    add(reg, "reproduction", "reproduction", actor="independent-lab", independent=True)
    reg.transition("N1", "INDEPENDENTLY_REPRODUCED", "independent-lab",
                   "Reproduced", ["reproduction"], commit_sha=COMMIT)
    add(reg, "review", "human_review", actor="research-team", conflict=True)
    with pytest.raises(ValueError, match="non-owner reviewer"):
        reg.transition("N1", "HUMAN_REVIEWED", "research-team", "Review", ["review"],
                       commit_sha=COMMIT)


def test_supported_requires_human_review_and_independent_panel_decision():
    reg = registry()
    advance_to_reviewed(reg)
    add(reg, "decision", "panel_decision", actor="panel-chair", conflict=True)
    with pytest.raises(ValueError, match="matching"):
        reg.transition("N1", "SUPPORTED", "other-reviewer", "Mismatched decision actor",
                       ["decision"], commit_sha=COMMIT)
    transition = reg.transition("N1", "SUPPORTED", "panel-chair", "Panel accepted scoped claim",
                                 ["decision"], commit_sha=COMMIT)
    assert transition.to_state == "SUPPORTED"
    assert reg.claim("N1")["state"] == "SUPPORTED"
    with pytest.raises(ValueError):
        reg.transition("N1", "REGISTERED", "owner", "Reopen", [])


def test_narrowed_decision_requires_revised_statement():
    reg = registry()
    advance_to_reviewed(reg)
    add(reg, "decision", "panel_decision", actor="panel-chair", conflict=True)
    with pytest.raises(ValueError, match="narrowed_statement"):
        reg.transition("N1", "NARROWED", "panel-chair", "Narrow scope", ["decision"],
                       commit_sha=COMMIT)
    reg.transition("N1", "NARROWED", "panel-chair", "Narrowed to tested domain",
                   ["decision"], commit_sha=COMMIT,
                   metadata={"narrowed_statement": "Supported only for benchmark domain A."})
    assert reg.claim("N1")["narrowed_statement"].startswith("Supported only")
