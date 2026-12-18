"""Referential integrity checks across observations, evidence, and claims."""
from dataclasses import dataclass, field
from typing import Iterable

from imia.evidence import EvidenceRecord
from imia.observations import ObservationRecord
from imia.verification import ClaimRecord


@dataclass
class TraceabilityResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    links_checked: int = 0

    def to_dict(self):
        return {
            "valid": self.valid,
            "errors": self.errors,
            "links_checked": self.links_checked,
        }


def validate_traceability(
    evidence_records: Iterable[EvidenceRecord],
    observations: Iterable[ObservationRecord] = (),
    claims: Iterable[ClaimRecord] = (),
    known_subject_ids: set[str] | None = None,
) -> TraceabilityResult:
    """Check IDs and references; does not judge evidence relevance or truth."""
    evidence = list(evidence_records)
    observation_list = list(observations)
    claim_list = list(claims)
    errors: list[str] = []
    evidence_by_id: dict[str, EvidenceRecord] = {}
    observation_ids: set[str] = set()
    links_checked = 0

    for record in evidence:
        errors.extend(f"evidence {record.evidence_id}: {e}" for e in record.validate())
        if record.evidence_id in evidence_by_id:
            errors.append(f"duplicate evidence_id: {record.evidence_id}")
        evidence_by_id[record.evidence_id] = record

    for observation in observation_list:
        errors.extend(
            f"observation {observation.observation_id}: {e}"
            for e in observation.validate()
        )
        if observation.observation_id in observation_ids:
            errors.append(f"duplicate observation_id: {observation.observation_id}")
        observation_ids.add(observation.observation_id)
        if known_subject_ids is not None and observation.subject_id not in known_subject_ids:
            errors.append(
                f"observation {observation.observation_id}: unknown subject_id "
                f"{observation.subject_id}"
            )
        for ref in observation.evidence_refs:
            links_checked += 1
            if ref not in evidence_by_id:
                errors.append(
                    f"observation {observation.observation_id}: missing evidence reference {ref}"
                )

    for claim in claim_list:
        if not claim.claim_id.strip() or not claim.statement.strip():
            errors.append("claim_id and statement must not be empty")
        for ref in claim.evidence_refs:
            links_checked += 1
            if ref not in evidence_by_id:
                errors.append(f"claim {claim.claim_id}: missing evidence reference {ref}")

    return TraceabilityResult(not errors, errors, links_checked)
