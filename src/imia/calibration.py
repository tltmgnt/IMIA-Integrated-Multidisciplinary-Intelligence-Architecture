"""Instrument calibration records with traceable reference metadata."""
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

from imia.units import Quantity


def _parse_aware(value: str, field_name: str) -> tuple[datetime | None, str | None]:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None, f"{field_name} must be an ISO-8601 timestamp"
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None, f"{field_name} must include a timezone"
    return parsed, None


@dataclass
class CalibrationRecord:
    calibration_id: str
    instrument_id: str
    calibrated_at: str
    valid_until: str
    reference_standard_id: str
    method: str
    standard_uncertainty: Quantity
    evidence_refs: list[str] = field(default_factory=list)
    laboratory: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in (
            "calibration_id", "instrument_id", "reference_standard_id", "method"
        ):
            if not getattr(self, name).strip():
                errors.append(f"{name} must not be empty")
        start, start_error = _parse_aware(self.calibrated_at, "calibrated_at")
        end, end_error = _parse_aware(self.valid_until, "valid_until")
        if start_error:
            errors.append(start_error)
        if end_error:
            errors.append(end_error)
        if start is not None and end is not None and end <= start:
            errors.append("valid_until must be later than calibrated_at")
        try:
            self.standard_uncertainty.validate()
            if self.standard_uncertainty.value < 0:
                errors.append("standard_uncertainty must be non-negative")
        except (ValueError, AttributeError) as exc:
            errors.append(f"standard_uncertainty invalid: {exc}")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
