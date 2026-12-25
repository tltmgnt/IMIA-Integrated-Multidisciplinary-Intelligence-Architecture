"""Local, auditable researcher workspace records.

Progress is explicitly user-declared. Evidence links are references only; adding
one never verifies a claim, validates a source, or certifies competence.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .research_navigator import get_pathway, load_catalog

SCHEMA_VERSION = "1.0.0"
PROGRESS_STATES = {"not_started", "in_progress", "completed", "revisit"}
EVIDENCE_KINDS = {"paper", "dataset", "code", "experiment", "formal_check", "other"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _identifier(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _validate_workspace(data: dict) -> dict:
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"workspace schema_version must be {SCHEMA_VERSION!r}")
    for key in ("questions", "progress", "projects"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"workspace field {key!r} must be a list")
    question_ids = [item.get("id") for item in data["questions"]]
    project_ids = [item.get("id") for item in data["projects"]]
    if len(question_ids) != len(set(question_ids)) or len(project_ids) != len(set(project_ids)):
        raise ValueError("workspace record IDs must be unique")
    known_questions = set(question_ids)
    for project in data["projects"]:
        if project.get("question_id") is not None and project["question_id"] not in known_questions:
            raise ValueError(f"project {project.get('id')!r} references an unknown question")
        if not isinstance(project.get("evidence"), list):
            raise ValueError("project evidence must be a list")
    for item in data["progress"]:
        if item.get("status") not in PROGRESS_STATES:
            raise ValueError(f"invalid progress status for {item.get('concept_id')!r}")
    return data


def init_workspace(path: str | Path) -> dict:
    """Create a new workspace without overwriting an existing file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "schema_version": SCHEMA_VERSION,
        "created_at": _now(),
        "updated_at": _now(),
        "questions": [],
        "progress": [],
        "projects": [],
        "interpretation": {
            "progress": "self-reported workflow status, not an assessment of knowledge or competence",
            "evidence": "user-supplied references; not source validation or claim verification",
        },
    }
    _write_new(target, data)
    return data


def _write_new(path: Path, data: dict) -> None:
    payload = json.dumps(data, indent=2, sort_keys=True) + "\n"
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        # Exclusive creation prevents silently replacing an existing workspace.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as destination:
            destination.write(payload)
            destination.flush()
            os.fsync(destination.fileno())
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def load_workspace(path: str | Path) -> dict:
    return _validate_workspace(json.loads(Path(path).read_text(encoding="utf-8")))


def _save(path: str | Path, data: dict) -> dict:
    target = Path(path)
    _validate_workspace(data)
    data["updated_at"] = _now()
    descriptor, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return data


def add_question(
    path: str | Path, *, title: str, question: str, domain: str,
    scope: str, desired_output: str, assumptions: list[str] | None = None,
) -> dict:
    data = load_workspace(path)
    record = {
        "id": _identifier("question"),
        "title": _required_text(title, "title"),
        "question": _required_text(question, "question"),
        "domain": _required_text(domain, "domain"),
        "scope": _required_text(scope, "scope"),
        "desired_output": _required_text(desired_output, "desired_output"),
        "assumptions": [_required_text(item, "assumption") for item in (assumptions or [])],
        "created_at": _now(),
        "status": "open",
    }
    data["questions"].append(record)
    _save(path, data)
    return record


def set_progress(path: str | Path, concept_id: str, status: str, note: str = "") -> dict:
    if status not in PROGRESS_STATES:
        raise ValueError(f"status must be one of: {', '.join(sorted(PROGRESS_STATES))}")
    catalog = load_catalog()
    concepts = {item["id"] for item in catalog["concepts"]}
    if concept_id not in concepts:
        raise KeyError(f"unknown concept {concept_id!r}")
    data = load_workspace(path)
    record = next((item for item in data["progress"] if item["concept_id"] == concept_id), None)
    if record is None:
        record = {"concept_id": concept_id, "created_at": _now()}
        data["progress"].append(record)
    record.update({"status": status, "note": note.strip(), "updated_at": _now()})
    _save(path, data)
    return record


def add_project(path: str | Path, *, title: str, pathway_id: str, question_id: str | None = None) -> dict:
    data = load_workspace(path)
    pathway = get_pathway(pathway_id)
    if question_id and question_id not in {item["id"] for item in data["questions"]}:
        raise KeyError(f"unknown question {question_id!r}")
    record = {
        "id": _identifier("project"),
        "title": _required_text(title, "title"),
        "pathway_id": pathway_id,
        "pathway_title": pathway["title"],
        "question_id": question_id,
        "created_at": _now(),
        "evidence": [],
    }
    data["projects"].append(record)
    _save(path, data)
    return record


def add_evidence(
    path: str | Path, project_id: str, *, label: str, uri: str,
    kind: str = "other", note: str = "",
) -> dict:
    if kind not in EVIDENCE_KINDS:
        raise ValueError(f"kind must be one of: {', '.join(sorted(EVIDENCE_KINDS))}")
    evidence = {
        "id": _identifier("evidence"),
        "label": _required_text(label, "label"),
        "uri": _required_text(uri, "uri"),
        "kind": kind,
        "note": note.strip(),
        "added_at": _now(),
        "verification_status": "unassessed",
    }
    data = load_workspace(path)
    project = next((item for item in data["projects"] if item["id"] == project_id), None)
    if project is None:
        raise KeyError(f"unknown project {project_id!r}")
    project["evidence"].append(evidence)
    _save(path, data)
    return evidence
