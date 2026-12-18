"""Referential integrity checks across observations, calibrations, evidence, and claims."""
from dataclasses import dataclass, field
from typing import Iterable

from imia.calibration import CalibrationRecord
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
    calibration_records: Iterable[CalibrationRecord] = (),
) -> TraceabilityResult:
    """Check IDs and references; does not judge evidence relevance or truth."""
    evidence = list(evidence_records)
    observation_list = list(observations)
    claim_list = list(claims)
    calibration_list = list(calibration_records)
    errors: list[str] = []
    evidence_by_id: dict[str, EvidenceRecord] = {}
    observation_ids: set[str] = set()
    calibration_ids: set[str] = set()
    links_checked = 0

    for record in evidence:
        errors.extend(f"evidence {record.evidence_id}: {e}" for e in record.validate())
        if record.evidence_id in evidence_by_id:
            errors.append(f"duplicate evidence_id: {record.evidence_id}")
        evidence_by_id[record.evidence_id] = record

    def check_evidence_refs(owner: str, refs: list[str]) -> None:
        nonlocal links_checked
        for ref in refs:
            links_checked += 1
            if ref not in evidence_by_id:
                errors.append(f"{owner}: missing evidence reference {ref}")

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
        check_evidence_refs(f"observation {observation.observation_id}", observation.evidence_refs)

    for calibration in calibration_list:
        errors.extend(
            f"calibration {calibration.calibration_id}: {e}"
            for e in calibration.validate()
        )
        if calibration.calibration_id in calibration_ids:
            errors.append(f"duplicate calibration_id: {calibration.calibration_id}")
        calibration_ids.add(calibration.calibration_id)
        check_evidence_refs(
            f"calibration {calibration.calibration_id}", calibration.evidence_refs
        )

    for claim in claim_list:
        if not claim.claim_id.strip() or not claim.statement.strip():
            errors.append("claim_id and statement must not be empty")
        check_evidence_refs(f"claim {claim.claim_id}", claim.evidence_refs)

    return TraceabilityResult(not errors, errors, links_checked)
