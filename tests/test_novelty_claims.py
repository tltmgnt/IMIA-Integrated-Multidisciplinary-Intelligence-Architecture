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


def test_duplicate_id_inside_batch_fails_without_partial_registration():
    registry = NoveltyRegistry()
    with pytest.raises(ValueError, match="duplicate claim ID in hypothesis batch"):
        register_novelty_hypotheses(
            registry,
            owner="owner",
            hypotheses=(NOVELTY_HYPOTHESES[0], NOVELTY_HYPOTHESES[0]),
        )
    with pytest.raises(KeyError, match="unknown novelty claim"):
        registry.claim("N1")
    assert registry.history() == ()


def test_late_existing_id_collision_fails_without_partial_registration():
    registry = NoveltyRegistry()
    registry.register_claim(
        "N2",
        owner="existing-owner",
        statement="Existing claim",
        prior_art_boundary="Existing prior-art boundary",
        falsifiers=("Existing falsifier",),
        components=("existing-component",),
    )

    with pytest.raises(ValueError, match="duplicate claim: N2"):
        register_novelty_hypotheses(
            registry,
            owner="owner",
            hypotheses=NOVELTY_HYPOTHESES[:2],
        )

    with pytest.raises(KeyError, match="unknown novelty claim"):
        registry.claim("N1")
    assert registry.claim("N2")["owner"] == "existing-owner"
    assert registry.history() == ()
