"""Universal, versioned theorem specifications for IMIA GTP-01.

This is a representation and registry-adapter layer, not a theorem prover.
It preserves the exact submitted proposition and keeps proof/claim governance
in the existing ProofRegistry and TECT-X authorities.
"""
from __future__ import annotations

import json
from collections import deque
from collections.abc import Mapping
from hashlib import sha256
from typing import Any

THEOREM_SCHEMA = "imia.general-theorem.v1"
FORMALIZATION_STATES = frozenset({"DRAFT", "NEEDS_REVIEW", "REVIEWED", "FORMALIZED"})
OBLIGATION_STATES = frozenset({"OPEN", "IN_PROGRESS", "DISCHARGED", "BLOCKED", "INCONCLUSIVE"})
SCOPE_KINDS = frozenset({"UNRESTRICTED", "BOUNDED", "FINITE", "CONDITIONAL", "LOCAL", "OTHER"})


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def canonical_theorem_json(specification: Mapping[str, Any]) -> str:
    """Return deterministic JSON text; reject NaN and non-JSON values."""
    if not isinstance(specification, Mapping):
        raise TypeError("theorem specification must be an object")
    return json.dumps(dict(specification), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def theorem_digest(specification: Mapping[str, Any]) -> str:
    """Return SHA-256 of the canonical specification (integrity, not authenticity)."""
    return sha256(canonical_theorem_json(specification).encode("utf-8")).hexdigest()


def _records(value: Any, field: str, errors: list[str]) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        errors.append(f"{field} must be an array")
        return []
    result = []
    for index, item in enumerate(value):
        if not isinstance(item, Mapping):
            errors.append(f"{field}[{index}] must be an object")
        else:
            result.append(item)
    return result


def validate_theorem_spec(specification: Any) -> list[str]:
    """Validate structure, references, and local dependency acyclicity only."""
    if not isinstance(specification, Mapping):
        return ["theorem specification must be an object"]
    errors: list[str] = []
    required = {"schema", "theorem_id", "title", "domain", "statement", "scope",
                "variables", "definitions", "assumptions", "conclusion",
                "dependencies", "proof_obligations"}
    allowed = required | {"metadata"}
    missing = sorted(required - set(specification))
    unknown = sorted(set(specification) - allowed)
    if missing:
        errors.append("missing required fields: " + ", ".join(missing))
    if unknown:
        errors.append("unknown fields: " + ", ".join(unknown))
    if "metadata" in specification and not isinstance(specification["metadata"], Mapping):
        errors.append("metadata must be an object")
    if specification.get("schema") != THEOREM_SCHEMA:
        errors.append("unsupported theorem schema")
    for field in ("theorem_id", "title", "domain"):
        if not _nonempty(specification.get(field)):
            errors.append(f"{field} must be a non-empty string")

    statement = specification.get("statement")
    if not isinstance(statement, Mapping):
        errors.append("statement must be an object")
    else:
        for field in ("language", "text"):
            if not _nonempty(statement.get(field)):
                errors.append(f"statement.{field} must be a non-empty string")
        if (not isinstance(statement.get("formalization_status"), str)
                or statement.get("formalization_status") not in FORMALIZATION_STATES):
            errors.append("statement.formalization_status is required and must be valid")
        if set(statement) != {"language", "text", "formalization_status"}:
            errors.append("statement contains missing or unknown fields")

    scope = specification.get("scope")
    if not isinstance(scope, Mapping):
        errors.append("scope must be an object")
    else:
        if not isinstance(scope.get("kind"), str) or scope.get("kind") not in SCOPE_KINDS:
            errors.append("scope.kind is invalid")
        if not _nonempty(scope.get("description")):
            errors.append("scope.description must be a non-empty string")
        if set(scope) != {"kind", "description"}:
            errors.append("scope contains missing or unknown fields")

    variables = _records(specification.get("variables", []), "variables", errors)
    definitions = _records(specification.get("definitions", []), "definitions", errors)
    assumptions = _records(specification.get("assumptions", []), "assumptions", errors)
    obligations = _records(specification.get("proof_obligations", []), "proof_obligations", errors)
    dependencies = _records(specification.get("dependencies", []), "dependencies", errors)
    conclusion = specification.get("conclusion")
    if not isinstance(conclusion, Mapping) or not _nonempty(conclusion.get("text")):
        errors.append("conclusion.text must be a non-empty string")
    elif set(conclusion) != {"text"}:
        errors.append("conclusion contains missing or unknown fields")
    if (isinstance(statement, Mapping) and isinstance(conclusion, Mapping)
            and _nonempty(statement.get("text")) and conclusion.get("text") != statement.get("text")):
            errors.append("conclusion.text must exactly preserve statement.text in schema v1")

    local_ids: set[str] = set()
    adjacency: dict[str, set[str]] = {}
    for field, records in (("variables", variables), ("definitions", definitions),
                           ("assumptions", assumptions), ("proof_obligations", obligations)):
        for index, record in enumerate(records):
            identifier = record.get("id")
            if not _nonempty(identifier):
                errors.append(f"{field}[{index}].id must be a non-empty string")
                continue
            allowed_record_fields = {
                "variables": {"id", "symbol", "type", "quantifier", "domain"},
                "definitions": {"id", "name", "statement", "text", "depends_on", "source_refs"},
                "assumptions": {"id", "name", "statement", "text", "depends_on", "source_refs"},
                "proof_obligations": {"id", "name", "statement", "text", "depends_on",
                                      "source_refs", "status", "evidence_refs"},
            }[field]
            if set(record) - allowed_record_fields:
                errors.append(f"{field}[{index}] contains unknown fields: "
                              + ", ".join(sorted(set(record) - allowed_record_fields)))
            if identifier in local_ids:
                errors.append(f"duplicate local artifact id: {identifier}")
            local_ids.add(identifier)
            adjacency.setdefault(identifier, set())
            if field == "variables":
                if not _nonempty(record.get("symbol")) or not _nonempty(record.get("type")):
                    errors.append(f"variables[{index}] requires symbol and type")
                if (not isinstance(record.get("quantifier"), str)
                        or record.get("quantifier") not in {"FORALL", "EXISTS", "FREE"}):
                    errors.append(f"variables[{index}].quantifier is invalid")
                if record.get("domain") is not None and not _nonempty(record.get("domain")):
                    errors.append(f"variables[{index}].domain must be a non-empty string when supplied")
            else:
                if not _nonempty(record.get("statement", record.get("text"))):
                    errors.append(f"{field}[{index}] requires statement or text")
                if record.get("name") is not None and not _nonempty(record.get("name")):
                    errors.append(f"{field}[{index}].name must be a non-empty string when supplied")
                for text_field in ("statement", "text"):
                    if text_field in record and not _nonempty(record.get(text_field)):
                        errors.append(f"{field}[{index}].{text_field} must be a non-empty string")
                for refs_field in ("source_refs", "depends_on"):
                    if refs_field in record and (
                        not isinstance(record[refs_field], list)
                        or not all(_nonempty(ref) for ref in record[refs_field])
                    ):
                        errors.append(f"{field}[{index}].{refs_field} must be an array of non-empty strings")
            if field == "proof_obligations":
                if (not isinstance(record.get("status", "OPEN"), str)
                        or record.get("status", "OPEN") not in OBLIGATION_STATES):
                    errors.append(f"proof_obligations[{index}].status is invalid")
                refs = record.get("evidence_refs")
                if refs is not None and (
                    not isinstance(refs, list) or not all(_nonempty(ref) for ref in refs)
                ):
                    errors.append(f"proof_obligations[{index}].evidence_refs must be an array of non-empty strings")
                if record.get("status") == "DISCHARGED" and (not isinstance(refs, list) or not refs):
                        errors.append(f"proof_obligations[{index}] marked DISCHARGED requires evidence_refs")

    for field, records in (("definitions", definitions), ("assumptions", assumptions),
                           ("proof_obligations", obligations)):
        for index, record in enumerate(records):
            refs = record.get("depends_on", [])
            if not isinstance(refs, list):
                errors.append(f"{field}[{index}].depends_on must be an array")
                continue
            for dependency in refs:
                if not _nonempty(dependency):
                    errors.append(f"{field}[{index}].depends_on contains an invalid id")
                elif dependency not in local_ids:
                    errors.append(f"{field}[{index}] references unknown local dependency: {dependency}")
                else:
                    adjacency.setdefault(dependency, set()).add(record["id"])

    external_seen: set[tuple[str, str]] = set()
    for index, dependency in enumerate(dependencies):
        artifact_id = dependency.get("artifact_id")
        relation = dependency.get("relation", "depends_on")
        if set(dependency) - {"artifact_id", "relation"}:
            errors.append(f"dependencies[{index}] contains unknown fields")
        if not _nonempty(artifact_id):
            errors.append(f"dependencies[{index}].artifact_id must be non-empty")
        if not _nonempty(relation):
            errors.append(f"dependencies[{index}].relation must be non-empty")
        if _nonempty(artifact_id) and _nonempty(relation):
            key = (artifact_id, relation)
            if key in external_seen:
                errors.append(f"duplicate external dependency: {artifact_id}")
            external_seen.add(key)

    indegree = {node: 0 for node in adjacency}
    for children in adjacency.values():
        for child in children:
            indegree[child] = indegree.get(child, 0) + 1
    queue = deque(sorted(node for node, degree in indegree.items() if degree == 0))
    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for child in sorted(adjacency.get(node, ())):
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    if visited != len(indegree):
        errors.append("local definition/proof-obligation dependency graph contains a cycle")
    return sorted(set(errors))


def create_theorem_spec(*, theorem_id: str, title: str, domain: str,
                        statement_text: str, statement_language: str = "natural_language",
                        scope_kind: str = "UNRESTRICTED",
                        scope_description: str = "The full proposition as stated.",
                        variables: list[dict[str, Any]] | None = None,
                        definitions: list[dict[str, Any]] | None = None,
                        assumptions: list[dict[str, Any]] | None = None,
                        conclusion_text: str | None = None,
                        dependencies: list[dict[str, Any]] | None = None,
                        proof_obligations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Build and validate a versioned theorem contract without executing code."""
    specification = {
        "schema": THEOREM_SCHEMA, "theorem_id": theorem_id, "title": title, "domain": domain,
        "statement": {"language": statement_language, "text": statement_text,
                      "formalization_status": "DRAFT"},
        "scope": {"kind": scope_kind, "description": scope_description},
        "variables": list(variables or []), "definitions": list(definitions or []),
        "assumptions": list(assumptions or []),
        "conclusion": {"text": conclusion_text if conclusion_text is not None else statement_text},
        "dependencies": list(dependencies or []), "proof_obligations": list(proof_obligations or []),
    }
    errors = validate_theorem_spec(specification)
    if errors:
        raise ValueError("invalid theorem specification: " + "; ".join(errors))
    return specification


def register_theorem_spec(registry: Any, specification: Mapping[str, Any]):
    """Return a new ProofRegistry with a PROPOSED theorem claim and declared edges.

    Existing ProofRegistry/TECT-X governance remains authoritative. This adapter
    never promotes a claim and never treats structural validity as proof.
    """
    from imia.proof_registry import Assumption, Claim, Dependency, ProofRegistry

    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    registry_errors = registry.validate()
    if registry_errors:
        raise ValueError("proof registry must validate: " + "; ".join(registry_errors))
    spec_errors = validate_theorem_spec(specification)
    if spec_errors:
        raise ValueError("theorem specification must validate: " + "; ".join(spec_errors))
    theorem_id = specification["theorem_id"]
    if any(item.get("artifact_id") == theorem_id for item in specification.get("dependencies", [])):
        raise ValueError("theorem cannot depend on itself")
    if any(item.id == theorem_id for item in registry.claims + registry.assumptions):
        raise ValueError(f"theorem artifact already exists in proof registry: {theorem_id}")

    known_ids = {item.id for item in registry.claims} | {item.id for item in registry.assumptions}
    new_assumptions = []
    new_edges = []
    for item in specification.get("assumptions", []):
        assumption_id = item["id"]
        assumption_text = item.get("statement", item.get("text"))
        if assumption_id in known_ids:
            existing = next((entry for entry in registry.assumptions if entry.id == assumption_id), None)
            if (existing is None or existing.statement != assumption_text
                    or existing.status != "ACTIVE"):
                raise ValueError(
                    f"assumption conflicts with or is not active in registry: {assumption_id}"
                )
        else:
            new_assumptions.append(Assumption(assumption_id, assumption_text, "ACTIVE"))
            known_ids.add(assumption_id)
        new_edges.append(Dependency(assumption_id, theorem_id, "assumption"))

    for item in specification.get("dependencies", []):
        artifact_id = item["artifact_id"]
        if artifact_id not in known_ids:
            raise ValueError(f"external dependency is not registered: {artifact_id}")
        new_edges.append(Dependency(artifact_id, theorem_id, item.get("relation", "depends_on")))

    provenance = ("theorem-spec-sha256:" + theorem_digest(specification),)
    updated = ProofRegistry(
        claims=list(registry.claims) + [
            Claim(theorem_id, specification["statement"]["text"], "PROPOSED", (), provenance)
        ],
        assumptions=list(registry.assumptions) + new_assumptions,
        dependencies=list(registry.dependencies) + new_edges,
        formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
    )
    errors = updated.validate()
    if errors:
        raise ValueError("registered theorem violates proof registry: " + "; ".join(errors))
    return updated
