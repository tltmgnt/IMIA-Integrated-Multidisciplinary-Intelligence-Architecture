"""Versioned TGA state envelopes and deterministic gap identities.

These contracts preserve typed graph information without claiming semantic or
scientific equivalence. They are adapters/contracts, not a replacement for TIC
or the recursive TGA analyzer.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

STATE_SCHEMA = "imia.tga-state/1.0"
GAP_ID_PREFIX = "tga-gap:v1:"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_EVIDENCE_STATES = {"linked", "unknown", "contradictory"}


def _canonical_json(value: Any) -> bytes:
    """Encode JSON data deterministically; reject NaN and non-JSON values."""
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("value must contain only finite JSON-compatible data") from exc


def validate_state_envelope(envelope: Any) -> list[str]:
    """Return structural validation errors for a versioned state envelope.

    Unknowns are first-class records. This function checks representation only;
    it does not authenticate evidence, validate domain meaning, or infer truth.
    """
    if not isinstance(envelope, Mapping):
        return ["state envelope must be an object"]

    errors: list[str] = []
    allowed = {
        "schema", "state_id", "revision", "nodes", "edges",
        "constraints", "evidence", "unknowns",
    }
    extra = set(envelope) - allowed
    missing = {"schema", "state_id", "revision", "nodes", "edges",
               "constraints", "evidence", "unknowns"} - set(envelope)
    if extra:
        errors.append("unsupported fields: " + ", ".join(sorted(extra)))
    if missing:
        errors.append("missing fields: " + ", ".join(sorted(missing)))
    if envelope.get("schema") != STATE_SCHEMA:
        errors.append(f"schema must equal {STATE_SCHEMA}")
    if not isinstance(envelope.get("state_id"), str) or not envelope.get("state_id", "").strip():
        errors.append("state_id must be a non-empty string")
    revision = envelope.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        errors.append("revision must be a non-negative integer")

    nodes = envelope.get("nodes")
    node_ids: set[str] = set()
    if not isinstance(nodes, list):
        errors.append("nodes must be an array")
    else:
        for index, node in enumerate(nodes):
            if not isinstance(node, Mapping):
                errors.append(f"nodes[{index}] must be an object")
                continue
            node_id = node.get("id")
            if not isinstance(node_id, str) or not node_id.strip():
                errors.append(f"nodes[{index}].id must be a non-empty string")
            elif node_id in node_ids:
                errors.append(f"duplicate node id: {node_id}")
            else:
                node_ids.add(node_id)
            if set(node) - {"id", "type", "attributes"}:
                errors.append(f"nodes[{index}] has unsupported fields")
            if "type" in node and not isinstance(node["type"], str):
                errors.append(f"nodes[{index}].type must be a string")
            if "attributes" in node and not isinstance(node["attributes"], Mapping):
                errors.append(f"nodes[{index}].attributes must be an object")

    edges = envelope.get("edges")
    edge_ids: set[tuple[Any, ...]] = set()
    if not isinstance(edges, list):
        errors.append("edges must be an array")
    else:
        for index, edge in enumerate(edges):
            if not isinstance(edge, Mapping):
                errors.append(f"edges[{index}] must be an object")
                continue
            if set(edge) != {"source", "target", "relation", "directed"}:
                errors.append(f"edges[{index}] must contain source, target, relation, directed only")
                continue
            source, target = edge["source"], edge["target"]
            relation, directed = edge["relation"], edge["directed"]
            if not isinstance(source, str) or source not in node_ids:
                errors.append(f"edges[{index}].source must reference a registered node")
            if not isinstance(target, str) or target not in node_ids:
                errors.append(f"edges[{index}].target must reference a registered node")
            if not isinstance(relation, str) or not relation.strip():
                errors.append(f"edges[{index}].relation must be a non-empty string")
            if not isinstance(directed, bool):
                errors.append(f"edges[{index}].directed must be boolean")
            if (isinstance(source, str) and isinstance(target, str)
                    and isinstance(relation, str) and isinstance(directed, bool)):
                identity = (source, target, relation, directed)
                if identity in edge_ids:
                    errors.append(f"duplicate edge: {identity!r}")
                edge_ids.add(identity)

    constraints = envelope.get("constraints")
    if not isinstance(constraints, Mapping):
        errors.append("constraints must be an object")
    else:
        for key in constraints:
            if not isinstance(key, str) or not key.strip():
                errors.append("constraint identifiers must be non-empty strings")
                break

    evidence = envelope.get("evidence")
    if not isinstance(evidence, list):
        errors.append("evidence must be an array")
    else:
        refs: set[str] = set()
        for index, record in enumerate(evidence):
            if not isinstance(record, Mapping):
                errors.append(f"evidence[{index}] must be an object")
                continue
            if set(record) - {"ref", "status", "digest"}:
                errors.append(f"evidence[{index}] has unsupported fields")
            ref, status = record.get("ref"), record.get("status")
            if not isinstance(ref, str) or not ref.strip():
                errors.append(f"evidence[{index}].ref must be a non-empty string")
            elif ref in refs:
                errors.append(f"duplicate evidence reference: {ref}")
            else:
                refs.add(ref)
            if not isinstance(status, str) or status not in _EVIDENCE_STATES:
                errors.append(f"evidence[{index}].status must be linked, unknown, or contradictory")
            digest = record.get("digest")
            if digest is not None and (not isinstance(digest, str) or not _SHA256.fullmatch(digest)):
                errors.append(f"evidence[{index}].digest must be a lowercase SHA-256 digest")

    unknowns = envelope.get("unknowns")
    if not isinstance(unknowns, list):
        errors.append("unknowns must be an array")
    else:
        for index, unknown in enumerate(unknowns):
            if not isinstance(unknown, Mapping) or set(unknown) != {"subject", "reason"}:
                errors.append(f"unknowns[{index}] must contain subject and reason")
                continue
            if any(not isinstance(unknown[key], str) or not unknown[key].strip()
                   for key in ("subject", "reason")):
                errors.append(f"unknowns[{index}] subject and reason must be non-empty strings")

    try:
        _canonical_json(dict(envelope))
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def _canonical_state(envelope: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize unordered state collections before hashing."""
    normalized = dict(envelope)
    normalized["nodes"] = sorted(
        (dict(item) for item in envelope["nodes"]), key=lambda item: item["id"]
    )
    normalized["edges"] = sorted(
        (dict(item) for item in envelope["edges"]),
        key=lambda item: (
            item["source"], item["target"], item["relation"], item["directed"]
        ),
    )
    normalized["evidence"] = sorted(
        (dict(item) for item in envelope["evidence"]), key=lambda item: item["ref"]
    )
    normalized["unknowns"] = sorted(
        (dict(item) for item in envelope["unknowns"]),
        key=lambda item: (item["subject"], item["reason"]),
    )
    return normalized


def state_digest(envelope: Mapping[str, Any]) -> str:
    """Hash the validated state independent of unordered collection order."""
    errors = validate_state_envelope(envelope)
    if errors:
        raise ValueError("invalid state envelope: " + "; ".join(errors))
    return hashlib.sha256(_canonical_json(_canonical_state(envelope))).hexdigest()


def canonical_gap_id(
    kind: str,
    subject: Any,
    observed_state_digest: str,
    target_state_digest: str,
) -> str:
    """Build a deterministic, namespaced gap ID bound to exact state digests.

    The subject is canonical JSON data. Display IDs from TIC remain separate and
    should be retained as source identifiers when adapting existing reports.
    """
    if not isinstance(kind, str) or not kind.strip():
        raise ValueError("kind must be a non-empty string")
    for name, digest in (
        ("observed_state_digest", observed_state_digest),
        ("target_state_digest", target_state_digest),
    ):
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise ValueError(f"{name} must be a lowercase SHA-256 digest")
    payload = {
        "schema": GAP_ID_PREFIX,
        "kind": kind,
        "subject": subject,
        "observed_state_digest": observed_state_digest,
        "target_state_digest": target_state_digest,
    }
    digest = hashlib.sha256(_canonical_json(payload)).hexdigest()
    return GAP_ID_PREFIX + digest
