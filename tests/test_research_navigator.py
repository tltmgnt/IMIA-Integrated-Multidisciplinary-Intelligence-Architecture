import json

import pytest

from imia.cli import main
from imia.research_navigator import (
    get_pathway,
    learning_plan,
    load_catalog,
    recommend_methods,
    resolve_resources,
    search_topics,
)


def test_default_catalog_loads_and_search_is_domain_filterable():
    catalog = load_catalog()
    results = search_topics("formal proof", catalog=catalog)
    assert results
    assert results[0]["match_score"] >= 1
    mathematics = search_topics("symbolic", domain="mathematics", catalog=catalog)
    assert mathematics
    assert all(item["domain"] == "mathematics" for item in mathematics)


def test_learning_plan_returns_prerequisites_before_target():
    catalog = load_catalog()
    plan = learning_plan("verification_proof", catalog=catalog)
    ids = [item["id"] for item in plan]
    assert ids[-1] == "verification_proof"
    positions = {item_id: index for index, item_id in enumerate(ids)}
    concepts = {item["id"]: item for item in catalog["concepts"]}
    for item_id in ids:
        for prerequisite in concepts[item_id]["prerequisites"]:
            assert positions[prerequisite] < positions[item_id]


def test_learning_plan_rejects_unknown_concept():
    with pytest.raises(KeyError, match="unknown concept"):
        learning_plan("not-a-concept")


def test_pathway_and_resource_resolution():
    pathway = get_pathway("mathematics")
    resources = resolve_resources(pathway["resources"])
    assert pathway["concepts"]
    assert all(item["path"].startswith("docs/") for item in resources)
    with pytest.raises(KeyError, match="unknown pathway"):
        get_pathway("not-a-pathway")


def test_method_ranking_exposes_basis_and_limits():
    ranked = recommend_methods("statistical sampling and uncertainty", limit=3)
    assert len(ranked) == 3
    assert ranked[0]["match_score"] > 0
    assert ranked[0]["recommendation_basis"] == "keyword_overlap"
    assert all(item["limits"] for item in ranked)


def test_method_ranking_rejects_nonpositive_limit():
    with pytest.raises(ValueError, match="at least 1"):
        recommend_methods("proof", limit=0)


def test_research_cli_prints_prerequisite_aware_plan(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["imia", "research", "plan", "verification_proof"])
    main()
    output = json.loads(capsys.readouterr().out)
    assert output["target"] == "verification_proof"
    assert output["learning_order"][-1]["id"] == "verification_proof"
    assert "does not certify competence" in output["note"]


def test_research_cli_lists_pathways(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["imia", "research", "pathways"])
    main()
    output = json.loads(capsys.readouterr().out)
    assert {item["id"] for item in output} >= {"mathematics", "empirical_science"}


def test_research_cli_method_lookup(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv", ["imia", "research", "methods", "causal intervention experiment", "--limit", "2"]
    )
    main()
    output = json.loads(capsys.readouterr().out)
    assert len(output["methods"]) == 2
    assert output["ranking_basis"]
