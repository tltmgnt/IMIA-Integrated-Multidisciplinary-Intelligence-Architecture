"""Integrity tests for the curated researcher knowledge navigation catalog."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "docs" / "research_knowledge_map.json"


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def test_catalog_has_unique_ids_and_existing_resources():
    catalog = load_catalog()
    resources = catalog["resources"]
    concepts = catalog["concepts"]
    methods = catalog["methods"]
    pathways = catalog["pathways"]

    for collection in (resources, concepts, methods, pathways):
        ids = [item["id"] for item in collection]
        assert len(ids) == len(set(ids))

    resource_ids = {item["id"] for item in resources}
    for resource in resources:
        assert (ROOT / resource["path"]).is_file()

    concept_ids = {item["id"] for item in concepts}
    for concept in concepts:
        assert set(concept["prerequisites"]) <= concept_ids
        assert set(concept["resources"]) <= resource_ids

    for method in methods:
        assert set(method["requires"]) <= concept_ids

    for pathway in pathways:
        assert pathway["concepts"]
        assert set(pathway["concepts"]) <= concept_ids
        assert set(pathway["resources"]) <= resource_ids
        assert pathway["deliverable"].strip()


def test_prerequisite_graph_is_acyclic():
    concepts = load_catalog()["concepts"]
    graph = {item["id"]: item["prerequisites"] for item in concepts}
    visiting = set()
    visited = set()

    def visit(node):
        if node in visiting:
            raise AssertionError(f"prerequisite cycle detected at {node}")
        if node in visited:
            return
        visiting.add(node)
        for prerequisite in graph[node]:
            visit(prerequisite)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node)


def test_pathways_include_prerequisites_in_learning_order():
    concepts = {item["id"]: item for item in load_catalog()["concepts"]}
    for pathway in load_catalog()["pathways"]:
        sequence = pathway["concepts"]
        positions = {concept_id: index for index, concept_id in enumerate(sequence)}
        assert len(sequence) == len(positions)
        for concept_id in sequence:
            for prerequisite in concepts[concept_id]["prerequisites"]:
                assert prerequisite in positions, (
                    f"{pathway['id']} omits prerequisite {prerequisite} "
                    f"for {concept_id}"
                )
                assert positions[prerequisite] < positions[concept_id]
        assert "evidence_synthesis" in sequence
