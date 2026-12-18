"""Transparent first-order standard-uncertainty budget calculations.

The initial implementation assumes independent input components. It does not
model covariance, nonlinear distributions, or Monte Carlo propagation.
"""
from dataclasses import asdict, dataclass, field
import math


@dataclass(frozen=True)
class UncertaintyComponent:
    name: str
    standard_uncertainty: float
    sensitivity_coefficient: float = 1.0

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("uncertainty component name must not be empty")
        if not math.isfinite(self.standard_uncertainty) or self.standard_uncertainty < 0:
            raise ValueError("standard uncertainty must be finite and non-negative")
        if not math.isfinite(self.sensitivity_coefficient):
            raise ValueError("sensitivity coefficient must be finite")

    @property
    def contribution(self) -> float:
        self.validate()
        return abs(self.sensitivity_coefficient) * self.standard_uncertainty


@dataclass
class UncertaintyBudget:
    output_name: str
    output_unit: str
    components: list[UncertaintyComponent] = field(default_factory=list)
    assumptions: list[str] = field(
        default_factory=lambda: ["input components are mutually independent"]
    )

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.output_name.strip():
            errors.append("output_name must not be empty")
        if not self.output_unit.strip():
            errors.append("output_unit must not be empty")
        if not self.components:
            errors.append("at least one uncertainty component is required")
        names: set[str] = set()
        for component in self.components:
            try:
                component.validate()
            except ValueError as exc:
                errors.append(f"{component.name}: {exc}")
            if component.name in names:
                errors.append(f"duplicate uncertainty component: {component.name}")
            names.add(component.name)
        if not self.assumptions:
            errors.append("assumptions must be recorded")
        return errors

    def standard_uncertainty(self) -> float:
        """Return combined standard uncertainty by root-sum-of-squares."""
        errors = self.validate()
        if errors:
            raise ValueError("; ".join(errors))
        return math.sqrt(sum(c.contribution ** 2 for c in self.components))

    def to_dict(self) -> dict:
        return {
            "output_name": self.output_name,
            "output_unit": self.output_unit,
            "components": [asdict(c) | {"contribution": c.contribution} for c in self.components],
            "combined_standard_uncertainty": self.standard_uncertainty(),
            "assumptions": list(self.assumptions),
        }


def propagate_sum_difference(
    uncertainties: list[float], sensitivity_coefficients: list[float] | None = None
) -> float:
    """Propagate independent standard uncertainties through y = f(x).

    For a first-order model, u(y) = sqrt(sum((df/dx_i * u(x_i))**2)).
    Supply signed sensitivity coefficients for sums, differences, or a
    locally linearized model. Signs do not affect the independent RSS result.
    """
    if not uncertainties:
        raise ValueError("at least one uncertainty is required")
    coefficients = sensitivity_coefficients or [1.0] * len(uncertainties)
    if len(coefficients) != len(uncertainties):
        raise ValueError("uncertainties and sensitivity coefficients must have equal length")
    components = [
        UncertaintyComponent(f"x{i}", u, coefficients[i])
        for i, u in enumerate(uncertainties)
    ]
    for component in components:
        component.validate()
    return math.sqrt(sum(c.contribution ** 2 for c in components))
