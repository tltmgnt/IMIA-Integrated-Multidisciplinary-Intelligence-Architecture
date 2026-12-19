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


def propagate_covariance(
    uncertainties: list[float],
    sensitivity_coefficients: list[float],
    covariance_matrix: list[list[float]],
    *,
    linearity: str = "unknown",
    allow_first_order_approximation: bool = False,
) -> dict:
    """Propagate a covariance matrix through a first-order measurement model.

    Computes u_c(y)^2 = J C J^T. The matrix must be finite, symmetric,
    positive semidefinite, and have diagonal entries matching the supplied
    standard uncertainties squared. Strongly nonlinear models are rejected
    unless the caller explicitly accepts a first-order approximation.
    """
    count = len(uncertainties)
    if count == 0:
        raise ValueError("at least one uncertainty is required")
    if len(sensitivity_coefficients) != count:
        raise ValueError("uncertainties and sensitivity coefficients must have equal length")
    if len(covariance_matrix) != count or any(len(row) != count for row in covariance_matrix):
        raise ValueError("covariance_matrix must be square and match the input count")
    if linearity not in {"locally_linear", "unknown", "strongly_nonlinear"}:
        raise ValueError("linearity must be locally_linear, unknown, or strongly_nonlinear")
    if linearity == "strongly_nonlinear" and not allow_first_order_approximation:
        raise ValueError("strongly nonlinear model: first-order propagation requires explicit override")
    for value in uncertainties + sensitivity_coefficients:
        if not math.isfinite(value):
            raise ValueError("uncertainties and sensitivities must be finite")
    if any(value < 0 for value in uncertainties):
        raise ValueError("standard uncertainties must be non-negative")
    matrix = [[float(value) for value in row] for row in covariance_matrix]
    if any(not math.isfinite(value) for row in matrix for value in row):
        raise ValueError("covariance entries must be finite")
    scale = max(1.0, *(abs(value) for row in matrix for value in row))
    tolerance = 1e-10 * scale
    for i in range(count):
        if abs(matrix[i][i] - uncertainties[i] ** 2) > tolerance:
            raise ValueError(f"covariance diagonal at index {i} must equal standard uncertainty squared")
        for j in range(count):
            if abs(matrix[i][j] - matrix[j][i]) > tolerance:
                raise ValueError("covariance_matrix must be symmetric")
    # Cholesky-like semidefinite check via all principal minors is exponential;
    # use a tolerant LDL^T factorization suitable for the small input matrices here.
    lower = [[0.0] * count for _ in range(count)]
    diagonal = [0.0] * count
    for i in range(count):
        for j in range(i):
            residual = matrix[i][j] - sum(
                lower[i][k] * diagonal[k] * lower[j][k] for k in range(j)
            )
            if abs(diagonal[j]) <= tolerance:
                if abs(residual) > tolerance:
                    raise ValueError("covariance_matrix must be positive semidefinite")
                lower[i][j] = 0.0
            else:
                lower[i][j] = residual / diagonal[j]
        pivot = matrix[i][i] - sum(
            lower[i][k] ** 2 * diagonal[k] for k in range(i)
        )
        if pivot < -tolerance:
            raise ValueError("covariance_matrix must be positive semidefinite")
        diagonal[i] = max(0.0, pivot)
        lower[i][i] = 1.0
    variance = sum(
        sensitivity_coefficients[i] * matrix[i][j] * sensitivity_coefficients[j]
        for i in range(count) for j in range(count)
    )
    if variance < -tolerance:
        raise ValueError("propagated variance is negative; covariance matrix is invalid")
    return {
        "combined_standard_uncertainty": math.sqrt(max(0.0, variance)),
        "variance": max(0.0, variance),
        "method": "FIRST_ORDER_COVARIANCE_PROPAGATION",
        "linearity": linearity,
        "warning": (
            "First-order approximation may be inaccurate for nonlinear models."
            if linearity != "locally_linear" else None
        ),
        "assumptions": ["covariance matrix describes the input uncertainties"],
    }
