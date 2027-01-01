import pytest

from imia.novelty_claims import NOVELTY_HYPOTHESES, register_novelty_hypotheses
from imia.novelty_registry import NoveltyRegistry


def test_all_seven_stable_hypotheses_register_as_draft():
    registry = NoveltyRegistry()
    ids = register_novelty_hypotheses(registry, owner="implementation-team")

    assert ids == ("N1", "N2", "N3", "N4", "N5", "N6", "N7")
    assert len({item.claim_id for item in NOVELTY_HYPOTHESES}) == 7
    for hypothesis in NOVELTY_HYPOTHESES:
        claim = registry.claim(hypothesis.claim_id)
        assert claim["state"] == "DRAFT"
        assert claim["owner"] == "implementation-team"
        assert claim["statement"] == hypothesis.statement
        assert claim["prior_art_boundary"] == hypothesis.prior_art_boundary
        assert claim["falsifiers"]
        assert claim["components"]
        assert claim["evidence"] == {}


def test_hypothesis_catalog_has_prior_art_falsifiers_and_evaluation_obligations():
    for hypothesis in NOVELTY_HYPOTHESES:
        assert hypothesis.prior_art_refs
        assert hypothesis.falsifiers
        assert hypothesis.component_refs
        assert hypothesis.required_evidence
        assert all(ref.startswith("PA-") for ref in hypothesis.prior_art_refs)


def test_registration_does_not_promote_or_create_evidence():
    registry = NoveltyRegistry()
    register_novelty_hypotheses(registry, owner="owner")
    assert all(registry.claim(f"N{i}")["state"] == "DRAFT" for i in range(1, 8))
    assert all(registry.claim(f"N{i}")["evidence"] == {} for i in range(1, 8))
    assert registry.history() == ()


def test_owner_is_required_and_duplicate_registration_fails_closed():
    registry = NoveltyRegistry()
    with pytest.raises(ValueError, match="owner"):
        register_novelty_hypotheses(registry, owner=" ")
    register_novelty_hypotheses(registry, owner="owner")
    with pytest.raises(ValueError, match="duplicate"):
        register_novelty_hypotheses(registry, owner="owner")
