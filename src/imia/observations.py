"""Typed scientific observations with explicit measurement context."""
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

from imia.units import Quantity


@dataclass
class ObservationRecord:
    observation_id: str
    subject_id: str
    property_name: str
    value: Quantity
    observed_at: str
    method: str
    evidence_refs: list[str] = field(default_factory=list)
    standard_uncertainty: float | None = None
    uncertainty_unit: str | None = None
    conditions: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> list[str]:
        errors: list[str] = []
        for name in ("observation_id", "subject_id", "property_name", "method"):
            if not getattr(self, name).strip():
                errors.append(f"{name} must not be empty")
        try:
            parsed = datetime.fromisoformat(self.observed_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                errors.append("observed_at must include a timezone")
        except ValueError:
            errors.append("observed_at must be an ISO-8601 timestamp")
        try:
            self.value.validate()
        except (ValueError, AttributeError) as exc:
            errors.append(f"value invalid: {exc}")
        if self.standard_uncertainty is not None:
            if self.standard_uncertainty < 0:
                errors.append("standard_uncertainty must be non-negative")
            if self.uncertainty_unit is None:
                errors.append("uncertainty_unit is required when uncertainty is provided")
            else:
                try:
                    Quantity(self.standard_uncertainty, self.uncertainty_unit).validate()
                    if self.value.unit in __import__("imia.units", fromlist=["UNITS"]).UNITS:
                        from imia.units import require_compatible
                        require_compatible(self.value, Quantity(
                            self.standard_uncertainty, self.uncertainty_unit
                        ))
                except ValueError as exc:
                    errors.append(f"uncertainty invalid: {exc}")
        elif self.uncertainty_unit is not None:
            errors.append("uncertainty_unit supplied without standard_uncertainty")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
