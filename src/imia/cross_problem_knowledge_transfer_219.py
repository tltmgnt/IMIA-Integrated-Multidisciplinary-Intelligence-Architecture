"""Milestone 219: auditable cross-problem method-transfer proposals.

A transfer can establish suitability of a research method for reuse only. It cannot
transfer theorem truth, proof validity, or resolution from a source campaign to a target.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from typing import Iterable

from imia.six_problem_evidence_dashboard_215 import MILLENNIUM_PROBLEMS

TRANSFER_TYPES = frozenset({
    "LEMMA_PATTERN", "PROOF_TECHNIQUE", "COMPUTATIONAL_METHOD",
    "FORMALIZATION_STRATEGY", "COUNTEREXAMPLE_PATTERN", "DATA_OR_BENCHMARK_METHOD",
})
TRANSFER_STATES = frozenset({
    "PROPOSED", "MAPPED", "TARGET_TESTED", "INDEPENDENTLY_REPRODUCED",
    "ACCEPTED_FOR_REUSE", "REJECTED", "INCONCLUSIVE", "BLOCKED",
})
TERMINAL_STATES = frozenset({"ACCEPTED_FOR_REUSE", "REJECTED", "INCONCLUSIVE", "BLOCKED"})
PROOF_VALIDITY = "NOT_VERIFIED"
THEOREM_RESOLUTION = "NOT_ASSESSED"


def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class KnowledgeTransfer:
    transfer_id: str
    source_problem_id: str
    target_problem_id: str
    transfer_type: str
    source_artifact_ref: str
    source_revision: str
    rationale: str
    applicability_assumptions: tuple[str, ...]
    target_validation_plan: str
    created_at: str
    state: str = "PROPOSED"
    mapping_ref: str = ""
    target_test_ref: str = ""
    independent_reproduction_ref: str = ""
    adjudication_ref: str = ""
    rejection_reason: str = ""

    def validate(self) -> "KnowledgeTransfer":
        for field in ("transfer_id", "source_problem_id", "target_problem_id",
                      "source_artifact_ref", "source_revision", "rationale",
                      "target_validation_plan", "created_at"):
            _nonempty(getattr(self, field), field)
        if self.source_problem_id not in MILLENNIUM_PROBLEMS:
            raise ValueError("unsupported source_problem_id")
        if self.target_problem_id not in MILLENNIUM_PROBLEMS:
            raise ValueError("unsupported target_problem_id")
        if self.source_problem_id == self.target_problem_id:
            raise ValueError("source and target problems must differ")
        if self.transfer_type not in TRANSFER_TYPES:
            raise ValueError("unsupported transfer_type")
        if self.state not in TRANSFER_STATES:
            raise ValueError("unsupported transfer state")
        if not isinstance(self.applicability_assumptions, tuple) or any(
                not isinstance(x, str) or not x.strip()
                for x in self.applicability_assumptions):
            raise ValueError("applicability_assumptions must be a tuple of non-empty strings")
        for field in ("mapping_ref", "target_test_ref",
                      "independent_reproduction_ref", "adjudication_ref"):
            value = getattr(self, field)
            if not isinstance(value, str):
                raise ValueError(f"{field} must be a string")
        if self.state in {"MAPPED", "TARGET_TESTED", "INDEPENDENTLY_REPRODUCED",
                          "ACCEPTED_FOR_REUSE"} and not self.mapping_ref.strip():
            raise ValueError("mapped-or-later transfer requires mapping_ref")
        if self.state in {"TARGET_TESTED", "INDEPENDENTLY_REPRODUCED",
                          "ACCEPTED_FOR_REUSE"} and not self.target_test_ref.strip():
            raise ValueError("tested-or-later transfer requires target_test_ref")
        if self.state in {"INDEPENDENTLY_REPRODUCED", "ACCEPTED_FOR_REUSE"} and not (
                self.independent_reproduction_ref.strip()):
            raise ValueError("reproduced-or-later transfer requires independent_reproduction_ref")
        if self.state == "ACCEPTED_FOR_REUSE" and not self.adjudication_ref.strip():
            raise ValueError("accepted reuse requires adjudication_ref")
        if self.state == "REJECTED" and not self.rejection_reason.strip():
            raise ValueError("rejected transfer requires rejection_reason")
        return self


@dataclass(frozen=True)
class TransferLedger:
    transfers: tuple[KnowledgeTransfer, ...]
    state_counts: tuple[tuple[str, int], ...]
    pair_counts: tuple[tuple[str, str, int], ...]
    missing_problem_ids: tuple[str, ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    ledger_sha256: str


def register_transfer(transfers: Iterable[KnowledgeTransfer],
                      transfer: KnowledgeTransfer) -> tuple[KnowledgeTransfer, ...]:
    """Append a validated proposal; duplicate IDs are rejected."""
    rows = tuple(transfers)
    transfer.validate()
    if any(not isinstance(row, KnowledgeTransfer) for row in rows):
        raise ValueError("all existing entries must be KnowledgeTransfer records")
    for row in rows:
        row.validate()
    if any(row.transfer_id == transfer.transfer_id for row in rows):
        raise ValueError("duplicate transfer_id")
    return rows + (transfer,)


def advance_transfer(transfer: KnowledgeTransfer, next_state: str, *,
                     evidence_ref: str = "", rejection_reason: str = "") -> KnowledgeTransfer:
    """Advance exactly one evidence-gated step; terminal states cannot be reopened."""
    transfer.validate()
    if transfer.state in TERMINAL_STATES:
        raise ValueError("terminal transfer state cannot be advanced")
    sequence = ("PROPOSED", "MAPPED", "TARGET_TESTED",
                "INDEPENDENTLY_REPRODUCED", "ACCEPTED_FOR_REUSE")
    if next_state in {"REJECTED", "INCONCLUSIVE", "BLOCKED"}:
        if next_state == "REJECTED":
            _nonempty(rejection_reason, "rejection_reason")
        return replace(transfer, state=next_state,
                       rejection_reason=rejection_reason)
    if next_state not in sequence or sequence.index(next_state) != sequence.index(transfer.state) + 1:
        raise ValueError("only the next sequential transfer state is permitted")
    _nonempty(evidence_ref, "evidence_ref")
    field = {
        "MAPPED": "mapping_ref",
        "TARGET_TESTED": "target_test_ref",
        "INDEPENDENTLY_REPRODUCED": "independent_reproduction_ref",
        "ACCEPTED_FOR_REUSE": "adjudication_ref",
    }[next_state]
    updated = replace(transfer, state=next_state, **{field: evidence_ref},
                      rejection_reason="")
    return updated.validate()


def build_transfer_ledger(transfers: Iterable[KnowledgeTransfer], *,
                          expected_problem_ids: tuple[str, ...] = MILLENNIUM_PROBLEMS
                          ) -> TransferLedger:
    if not isinstance(expected_problem_ids, tuple) or not expected_problem_ids:
        raise ValueError("expected_problem_ids must be a non-empty tuple")
    if len(expected_problem_ids) != len(set(expected_problem_ids)) or any(
            p not in MILLENNIUM_PROBLEMS for p in expected_problem_ids):
        raise ValueError("expected_problem_ids must be unique supported problem IDs")
    rows = tuple(transfers)
    seen = set()
    for row in rows:
        row.validate()
        if row.transfer_id in seen:
            raise ValueError("duplicate transfer_id")
        seen.add(row.transfer_id)
        if row.source_problem_id not in expected_problem_ids or row.target_problem_id not in expected_problem_ids:
            raise ValueError("transfer endpoint outside expected_problem_ids")
    counts = tuple((state, sum(row.state == state for row in rows))
                   for state in sorted(TRANSFER_STATES))
    pairs = {}
    for row in rows:
        key = (row.source_problem_id, row.target_problem_id)
        pairs[key] = pairs.get(key, 0) + 1
    fields = dict(
        transfers=rows,
        state_counts=counts,
        pair_counts=tuple((a, b, n) for (a, b), n in sorted(pairs.items())),
        missing_problem_ids=tuple(p for p in expected_problem_ids if not any(
            p in (row.source_problem_id, row.target_problem_id) for row in rows)),
        proof_validity=PROOF_VALIDITY,
        theorem_resolution=THEOREM_RESOLUTION,
        claim_state_mutated=False,
    )
    return TransferLedger(**fields, ledger_sha256=_digest(fields))


def validate_transfer_ledger(ledger: TransferLedger) -> bool:
    if not isinstance(ledger, TransferLedger):
        raise ValueError("TransferLedger required")
    for row in ledger.transfers:
        row.validate()
    fields = {k: v for k, v in asdict(ledger).items() if k != "ledger_sha256"}
    if _digest(fields) != ledger.ledger_sha256:
        raise ValueError("transfer ledger digest mismatch")
    if (ledger.proof_validity, ledger.theorem_resolution,
            ledger.claim_state_mutated) != (PROOF_VALIDITY, THEOREM_RESOLUTION, False):
        raise ValueError("knowledge transfer cannot promote theorem or proof state")
    return True
