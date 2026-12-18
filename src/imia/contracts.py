"""Versioned scientific artifact contracts."""
from dataclasses import asdict, dataclass, field
from typing import Any
import hashlib
import json

SCHEMA_VERSION = "1.0"

@dataclass
class Node:
    id: str
    label: str
    kind: str = "entity"
    domain: str = "unspecified"
    attributes: dict[str, Any] = field(default_factory=dict)

@dataclass
class Edge:
    source: str
    target: str
    relation: str
    directed: bool = True
    attributes: dict[str, Any] = field(default_factory=dict)

@dataclass
class Constraint:
    id: str
    description: str
    status: str = "unknown"

@dataclass
class ScientificSystem:
    system_id: str
    title: str
    domain: str
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    constraints: list[Constraint] = field(default_factory=list)
    observations: list[dict[str, Any]] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    schema_version: str = SCHEMA_VERSION
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> list[str]:
        errors = []
        if self.schema_version != SCHEMA_VERSION:
            errors.append(f"unsupported schema_version: {self.schema_version}")
        if not self.system_id.strip():
            errors.append("system_id must not be empty")
        ids = [n.id for n in self.nodes]
        if len(ids) != len(set(ids)):
            errors.append("node ids must be unique")
        known = set(ids)
        for edge in self.edges:
            if edge.source not in known:
                errors.append(f"edge source not found: {edge.source}")
            if edge.target not in known:
                errors.append(f"edge target not found: {edge.target}")
            if not edge.relation.strip():
                errors.append("edge relation must not be empty")
        cids = [c.id for c in self.constraints]
        if len(cids) != len(set(cids)):
            errors.append("constraint ids must be unique")
        for c in self.constraints:
            if c.status not in {"satisfied", "violated", "unknown"}:
                errors.append(f"invalid constraint status: {c.id}")
        return errors

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScientificSystem":
        return cls(
            system_id=data["system_id"], title=data.get("title", data["system_id"]),
            domain=data.get("domain", "unspecified"),
            nodes=[Node(**x) for x in data.get("nodes", [])],
            edges=[Edge(**x) for x in data.get("edges", [])],
            constraints=[Constraint(**x) for x in data.get("constraints", [])],
            observations=data.get("observations", []), assumptions=data.get("assumptions", []),
            schema_version=data.get("schema_version", SCHEMA_VERSION),
            metadata=data.get("metadata", {}),
        )

    def to_dict(self):
        return asdict(self)

    def content_digest(self) -> str:
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()
