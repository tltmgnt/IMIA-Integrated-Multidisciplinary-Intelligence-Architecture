"""Event-specific execution handlers for Rust CNF input-integrity candidates.

The Rust classifier remains the detector. This adapter validates each occurrence
against an explicit canonical event contract, requires event-specific evidence
and content-addressed artifacts, then persists a non-promoting receipt.
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .uee_imia_runtime import validate_uee_snapshots
from .ueee_receipts import persist_execution_receipt

SOURCE_COMPONENT = "rust/imia-cnf/src/eventuality.rs"
_SHA256_REF = re.compile(r"^(?:artifact:)?sha256:[0-9a-f]{64}$")
_INPUT_EVIDENCE_KEYS: dict[str, frozenset[str]] = {
    "E001": frozenset({"input_sha256", "variables", "clauses"}),
    "E002": frozenset({"empty_formula"}),
    "E003": frozenset({"contains_empty_clause"}),
    "E004": frozenset({"variable_count"}),
    "E005": frozenset({"clause_count"}),
    "E006": frozenset({"clauses_with_duplicate_literals"}),
    "E007": frozenset({"duplicate_clauses"}),
    "E008": frozenset({"tautological_clauses"}),
    "E009": frozenset({"line", "diagnostic", "input_sha256"}),
    "E010": frozenset({"line", "diagnostic", "input_sha256"}),
    "E011": frozenset({"line", "diagnostic", "input_sha256"}),
    "E012": frozenset({"line", "diagnostic", "input_sha256"}),
    "E013": frozenset({"expected_variable_count", "actual_variable_count"}),
    "E014": frozenset({"expected_histogram", "actual_histogram"}),
    "E015": frozenset({"expected_literal_count", "actual_literal_count"}),
    "E016": frozenset({"expected_sha256", "actual_sha256"}),
    "E017": frozenset({"captured_sha256", "current_sha256"}),
    "E018": frozenset({"input_sha256", "equivalent_encoding_sha256"}),
    "E019": frozenset({"input_sha256", "canonical_sha256"}),
    "E020": frozenset({"profile_message", "input_sha256"}),
}


@dataclass(frozen=True)
class CNFEventContract:
    event_id: str
    eventuality: str
    required_response: str
    proposed_transition: str
    terminal_disposition: str
    execution_disposition: str
    recovery_action: str
    summary: str


# Every event is explicit. No generic fallback or policy inferred from a domain label.
CNF_EVENT_CONTRACTS: dict[str, CNFEventContract] = {
    "E001": CNFEventContract("E001", "Valid CNF input", "Parse and calculate canonical identity", "CONTINUE", "CONTINUE", "HANDLED", "NONE", "Valid DIMACS input was classified; canonical identity remains a separate artifact."),
    "E002": CNFEventContract("E002", "Empty formula", "Apply defined empty-CNF semantics", "VALIDATE", "VALIDATE", "REVALIDATE", "NONE", "Empty-CNF semantics require the declared zero-variable/zero-clause interpretation."),
    "E003": CNFEventContract("E003", "Empty clause", "Recognize immediate contradiction", "VERIFY", "VERIFY", "REVALIDATE", "NONE", "An empty clause is a direct contradiction witness; preserve the original formula and verify semantics."),
    "E004": CNFEventContract("E004", "Zero variables", "Validate formula semantics", "CONTINUE", "CONTINUE", "HANDLED", "NONE", "Zero-variable formula condition was classified without rewriting the input."),
    "E005": CNFEventContract("E005", "Zero clauses", "Recognize trivially satisfiable formula", "VERIFY", "VERIFY", "REVALIDATE", "NONE", "A formula with zero clauses satisfies the empty conjunction convention; retain the declared variable universe."),
    "E006": CNFEventContract("E006", "Duplicate literals", "Apply declared normalization policy", "RECORD", "RECORD", "HANDLED", "NONE", "Duplicate literals were detected; no normalization is applied by this handler."),
    "E007": CNFEventContract("E007", "Duplicate clauses", "Preserve or normalize consistently", "RECORD", "RECORD", "HANDLED", "NONE", "Duplicate clauses were detected; preserve source bytes and record the duplicate count."),
    "E008": CNFEventContract("E008", "Tautological clause", "Detect complementary literals", "RECORD", "RECORD", "HANDLED", "NONE", "A tautological clause was detected; preserve the source representation and record the finding."),
    "E009": CNFEventContract("E009", "Out-of-range variable", "Reject malformed input", "REJECT", "REJECT", "REJECTED", "ESCALATE", "A literal exceeds the declared variable range; reject input and retain the parser diagnostic."),
    "E010": CNFEventContract("E010", "Invalid literal encoding", "Reject and preserve diagnostic", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Invalid literal encoding was detected; reject input and preserve the parser diagnostic."),
    "E011": CNFEventContract("E011", "Malformed DIMACS header", "Reject", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Malformed DIMACS header was detected; reject input and retain the parser diagnostic."),
    "E012": CNFEventContract("E012", "Declared clause count mismatch", "Reject", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Declared clause count does not match parsed clauses; reject input and retain the diagnostic."),
    "E013": CNFEventContract("E013", "Declared variable count mismatch", "Reject or apply explicit normalization policy", "REVIEW", "REVIEW", "REVALIDATE", "ESCALATE", "Manifest variable count differs from parsed input; require explicit review, never silently normalize."),
    "E014": CNFEventContract("E014", "Clause histogram mismatch", "Reject manifest", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Clause-width histogram differs from the manifest; reject the manifest binding."),
    "E015": CNFEventContract("E015", "Variable clause literal count mismatch", "Reject manifest", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Literal count differs from the manifest; reject the manifest binding."),
    "E016": CNFEventContract("E016", "Input digest mismatch", "Reject identity binding", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Input digest differs from the expected identity; reject the identity binding."),
    "E017": CNFEventContract("E017", "Input changes after capture", "Invalidate dependent evidence", "REVERIFY", "REVERIFY", "REVALIDATE", "ESCALATE", "Captured input bytes changed; dependent evidence requires re-verification."),
    "E018": CNFEventContract("E018", "Equivalent formulas with different encodings", "Record equivalence separately", "REVIEW", "REVIEW", "REVALIDATE", "NONE", "Equivalent formula encodings are distinct artifacts; record equivalence without collapsing provenance."),
    "E019": CNFEventContract("E019", "Noncanonical serialization", "Normalize without losing original bytes", "RECORD", "RECORD", "HANDLED", "NONE", "Noncanonical serialization was detected; retain original bytes and use canonical output only as a separate artifact."),
    "E020": CNFEventContract("E020", "Unsupported encoding", "Do not silently reinterpret", "REJECT", "REJECT", "REJECTED", "ESCALATE", "Unsupported encoding was detected; reject without reinterpretation."),
}


class CNFEventHandlerError(ValueError):
    """An event-specific CNF handler refused incomplete or inconsistent evidence."""


def _field(value: Any, name: str) -> Any:
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def _evidence_map(values: Sequence[str]) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in values:
        if item == "DIMACS profile requires ASCII input bytes":
            key, value = "profile_message", item
        elif isinstance(item, str) and "=" in item:
            key, value = item.split("=", 1)
        else:
            raise CNFEventHandlerError("classifier evidence must use recognized records")
        if not key or not value or key in parsed:
            raise CNFEventHandlerError("classifier evidence has an empty or duplicate key/value")
        parsed[key] = value
    return parsed


def dispatch_cnf_event(
    store: Any,
    session_id: str,
    occurrence: Any,
    *,
    catalog_event: Mapping[str, Any],
    source_commit: str,
    executor_id: str,
    environment_id: str,
    attempt: int,
    artifact_refs: Sequence[str],
    inventory_digest: str,
) -> dict[str, Any]:
    """Dispatch one Rust E001-E020 candidate and persist its non-promoting receipt.

    catalog_event must originate from the byte-pinned canonical snapshot validator.
    This function neither parses DIMACS nor manufactures detector output.
    """
    event_id = _field(occurrence, "event_id")
    contract = CNF_EVENT_CONTRACTS.get(event_id) if isinstance(event_id, str) else None
    if contract is None:
        raise CNFEventHandlerError("no event-specific CNF handler is registered")
    if not isinstance(catalog_event, Mapping):
        raise CNFEventHandlerError("validated canonical catalog event is required")
    expected_definition = {
        "event_id": contract.event_id,
        "eventuality": contract.eventuality,
        "required_response": contract.required_response,
        "proposed_transition": contract.proposed_transition,
        "terminal_disposition": contract.terminal_disposition,
        "source_component": SOURCE_COMPONENT,
    }
    for key, expected in expected_definition.items():
        if catalog_event.get(key) != expected:
            raise CNFEventHandlerError(f"canonical event definition mismatch for {event_id}: {key}")

    raw_evidence = _field(occurrence, "evidence")
    if not isinstance(raw_evidence, (list, tuple)):
        raise CNFEventHandlerError("Rust classifier evidence list is required")
    observed = _evidence_map(raw_evidence)
    missing = _INPUT_EVIDENCE_KEYS[event_id] - observed.keys()
    if missing:
        raise CNFEventHandlerError(
            f"{event_id} classifier evidence missing required keys: {', '.join(sorted(missing))}"
        )
    if not isinstance(artifact_refs, (list, tuple)) or not artifact_refs:
        raise CNFEventHandlerError("content-addressed classifier/input artifacts are required")
    if any(not isinstance(ref, str) or not _SHA256_REF.fullmatch(ref) for ref in artifact_refs):
        raise CNFEventHandlerError("artifact references must be valid content-addressed artifact:sha256:<64-hex> or sha256:<64-hex> values")

    occurrence_id = _field(occurrence, "occurrence_id")
    if not isinstance(occurrence_id, str) or not occurrence_id.strip():
        raise CNFEventHandlerError("caller-assigned unique occurrence_id is required")
    handler_ref = f"{SOURCE_COMPONENT}#{event_id}:v1"
    summary = (
        f"{contract.summary} Canonical policy: {contract.required_response}; "
        f"terminal intent={contract.terminal_disposition}. "
        "This receipt records handling only; it does not verify a claim or authorize promotion."
    )
    receipt = {
        "scenario_id": event_id,
        "occurrence_id": occurrence_id.strip(),
        "source_commit": source_commit,
        "handler_ref": handler_ref,
        "executor_id": executor_id,
        "environment_id": environment_id,
        "attempt": attempt,
        "evidence_refs": list(artifact_refs),
        "disposition": contract.execution_disposition,
        "recovery": contract.recovery_action,
        "summary": summary,
        "promotion": "NOT_AUTHORIZED",
    }
    persisted = persist_execution_receipt(
        store, session_id, receipt, inventory_digest=inventory_digest
    )
    return {
        "event_id": event_id,
        "handler_ref": handler_ref,
        "execution_disposition": contract.execution_disposition,
        "recovery_action": contract.recovery_action,
        "terminal_disposition_intent": contract.terminal_disposition,
        "persisted_event": persisted,
        "coverage_status": "NOT_VERIFIED",
        "promotion": "NOT_AUTHORIZED",
    }



def dispatch_cnf_event_from_snapshots(
    store: Any,
    session_id: str,
    occurrence: Any,
    *,
    catalog_bytes: bytes,
    registry_bytes: bytes,
    catalog_sha256: str,
    registry_sha256: str,
    source_commit: str,
    executor_id: str,
    environment_id: str,
    attempt: int,
    artifact_refs: Sequence[str],
) -> dict[str, Any]:
    """Validate byte-pinned catalog/registry snapshots before event dispatch."""
    _, _, definitions = validate_uee_snapshots(
        catalog_bytes, registry_bytes,
        catalog_sha256=catalog_sha256,
        registry_sha256=registry_sha256,
    )
    event_id = _field(occurrence, "event_id")
    if not isinstance(event_id, str) or event_id not in definitions:
        raise CNFEventHandlerError("event is absent from the validated canonical registry")
    registry_event = definitions[event_id]
    return dispatch_cnf_event(
        store, session_id, occurrence,
        catalog_event=registry_event,
        source_commit=source_commit,
        executor_id=executor_id,
        environment_id=environment_id,
        attempt=attempt,
        artifact_refs=artifact_refs,
        inventory_digest=registry_sha256,
    )
