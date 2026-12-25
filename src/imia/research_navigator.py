"""Catalog-backed researcher navigation helpers.

The navigator is deterministic and advisory: it searches curated metadata and
computes prerequisite closures. It does not evaluate scientific claims.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


DEFAULT_CATALOG = Path(__file__).resolve().parents[2] / "docs" / "research_knowledge_map.json"


def load_catalog(path: str | Path | None = None) -> dict:
    """Load the checked-in navigation catalog or an explicitly supplied file."""
    catalog_path = Path(path) if path is not None else DEFAULT_CATALOG
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    for key in ("resources", "concepts", "methods", "pathways"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"catalog field {key!r} must be a list")
    return data


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", value.lower()) if len(token) > 2}


def search_topics(query: str, *, domain: str | None = None, catalog: dict | None = None) -> list[dict]:
    """Return concepts ranked by lexical overlap with their curated metadata."""
    data = catalog or load_catalog()
    terms = _tokens(query)
    results = []
    for concept in data["concepts"]:
        if domain and concept["domain"].casefold() != domain.casefold():
            continue
        searchable = " ".join(
            [concept["id"], concept["title"], concept["domain"], *concept["resources"]]
        )
        matched = sorted(terms & _tokens(searchable))
        if not terms or matched:
            results.append({
                **concept,
                "match_score": len(matched),
                "matched_terms": matched,
            })
    return sorted(results, key=lambda item: (-item["match_score"], item["title"].casefold()))


def get_pathway(pathway_id: str, *, catalog: dict | None = None) -> dict:
    """Return one named learning pathway or raise a useful KeyError."""
    data = catalog or load_catalog()
    for pathway in data["pathways"]:
        if pathway["id"] == pathway_id:
            return pathway
    available = ", ".join(item["id"] for item in data["pathways"])
    raise KeyError(f"unknown pathway {pathway_id!r}; available pathways: {available}")


def learning_plan(concept_id: str, *, catalog: dict | None = None) -> list[dict]:
    """Return prerequisite closure in topological learning order."""
    data = catalog or load_catalog()
    concepts = {item["id"]: item for item in data["concepts"]}
    if concept_id not in concepts:
        raise KeyError(f"unknown concept {concept_id!r}")
    ordered: list[dict] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            raise ValueError(f"prerequisite cycle detected at {node!r}")
        if node in visited:
            return
        if node not in concepts:
            raise ValueError(f"unknown prerequisite {node!r}")
        visiting.add(node)
        for prerequisite in concepts[node]["prerequisites"]:
            visit(prerequisite)
        visiting.remove(node)
        visited.add(node)
        ordered.append(concepts[node])

    visit(concept_id)
    return ordered


def recommend_methods(query: str, *, catalog: dict | None = None, limit: int = 5) -> list[dict]:
    """Rank methods by transparent keyword overlap; never infer suitability as fact."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    data = catalog or load_catalog()
    terms = _tokens(query)
    ranked = []
    for method in data["methods"]:
        searchable = " ".join([method["label"], method["use_when"], method["limits"]])
        matched = sorted(terms & _tokens(searchable))
        ranked.append({
            **method,
            "match_score": len(matched),
            "matched_terms": matched,
            "recommendation_basis": "keyword_overlap" if matched else "catalog_fallback",
        })
    ranked.sort(key=lambda item: (-item["match_score"], item["label"].casefold()))
    return ranked[:limit]


def resolve_resources(resource_ids: list[str], *, catalog: dict | None = None) -> list[dict]:
    """Resolve resource IDs to repository-relative paths."""
    data = catalog or load_catalog()
    resources = {item["id"]: item for item in data["resources"]}
    missing = sorted(set(resource_ids) - set(resources))
    if missing:
        raise KeyError(f"unknown resource IDs: {', '.join(missing)}")
    return [resources[item] for item in resource_ids]
