"""Typed, provenance-aware uncertainty contract for measured point clouds.

Coordinate bounds are deterministic absolute-error bounds, not standard
errors, confidence intervals, or probability distributions.
"""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from typing import Any

SCHEMA = "imia.point-cloud-uncertainty.v1"
SAMPLING_DESIGNS = {"census", "probability", "convenience", "unknown"}
MISSINGNESS_STATES = {"none", "known", "unknown"}
DEPENDENCE_MODELS = {"independent", "clustered", "temporal", "spatial", "mixed", "unknown"}
SAMPLING_SCHEMES = {"simple_random_with_replacement", "simple_random_without_replacement", "stratified", "cluster", "systematic", "unknown"}
NOISE_MODELS = {"bounded", "gaussian", "empirical", "unknown"}
CALIBRATION_STATES = {"traceable", "unavailable", "unknown"}


def _non_empty(value: Any, name: str, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


@dataclass(frozen=True)
class PointCloudUncertainty:
    """Declared measurement/sampling uncertainty for one ordered point cloud.

    `coordinate_error_bounds` is either a point-by-coordinate matrix of
    non-negative absolute bounds, or None when the bounds are unknown.
    Every other uncertainty dimension is explicitly categorized; unknown is
    a valid declaration and is never silently treated as zero.
    """

    point_count: int
    coordinate_dimension: int
    coordinate_unit: str
    coordinate_error_bounds: tuple[tuple[float, ...], ...] | None
    sampling_design: str = "unknown"
    sampling_scheme: str = "unknown"
    missingness: str = "unknown"
    dependence: str = "unknown"
    noise_model: str = "unknown"
    calibration_status: str = "unknown"
    instrument_id: str | None = None
    calibration_ref: str | None = None
    localization_method: str | None = None
    missingness_description: str | None = None
    dependence_description: str | None = None
    provenance_refs: tuple[str, ...] = ()
    schema: str = SCHEMA

    def __post_init__(self) -> None:
        if self.schema != SCHEMA:
            raise ValueError(f"schema must be {SCHEMA}")
        for value, name in ((self.point_count, "point_count"),
                            (self.coordinate_dimension, "coordinate_dimension")):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        _non_empty(self.coordinate_unit, "coordinate_unit")
        for value, name, choices in (
            (self.sampling_design, "sampling_design", SAMPLING_DESIGNS),
            (self.sampling_scheme, "sampling_scheme", SAMPLING_SCHEMES),
            (self.missingness, "missingness", MISSINGNESS_STATES),
            (self.dependence, "dependence", DEPENDENCE_MODELS),
            (self.noise_model, "noise_model", NOISE_MODELS),
            (self.calibration_status, "calibration_status", CALIBRATION_STATES),
        ):
            if value not in choices:
                raise ValueError(f"{name} must be one of {sorted(choices)}")
        for value, name in (
            (self.instrument_id, "instrument_id"),
            (self.calibration_ref, "calibration_ref"),
            (self.localization_method, "localization_method"),
            (self.missingness_description, "missingness_description"),
            (self.dependence_description, "dependence_description"),
        ):
            _non_empty(value, name, optional=True)
        if self.calibration_status == "traceable" and not self.calibration_ref:
            raise ValueError("traceable calibration requires calibration_ref")
        if self.missingness == "known" and not self.missingness_description:
            raise ValueError("known missingness requires missingness_description")
        if self.dependence in {"clustered", "temporal", "spatial", "mixed"} and not self.dependence_description:
            raise ValueError("structured dependence requires dependence_description")
        if self.coordinate_error_bounds is not None:
            if len(self.coordinate_error_bounds) != self.point_count:
                raise ValueError("coordinate_error_bounds must contain one row per point")
            for row in self.coordinate_error_bounds:
                if len(row) != self.coordinate_dimension:
                    raise ValueError("each coordinate_error_bounds row must match coordinate_dimension")
                for bound in row:
                    if isinstance(bound, bool) or not isinstance(bound, (int, float)):
                        raise ValueError("coordinate error bounds must be numeric")  # noqa: TRY004
                    if not isfinite(bound) or bound < 0:
                        raise ValueError("coordinate error bounds must be finite and non-negative")
        if isinstance(self.provenance_refs, (str, bytes)):
            raise ValueError("provenance_refs must be a sequence of non-empty strings")  # noqa: TRY004
        refs = tuple(_non_empty(ref, "provenance_ref") for ref in self.provenance_refs)
        if len(set(refs)) != len(refs):
            raise ValueError("provenance_refs must be unique")
        object.__setattr__(self, "provenance_refs", refs)

    @classmethod
    def from_dict(cls, record: Mapping[str, Any]) -> "PointCloudUncertainty":
        if not isinstance(record, Mapping):
            raise ValueError("uncertainty record must be a mapping")  # noqa: TRY004
        allowed = {
            "schema", "point_count", "coordinate_dimension", "coordinate_unit",
            "coordinate_error_bounds", "sampling_design", "sampling_scheme", "missingness", "dependence",
            "noise_model", "calibration_status", "instrument_id", "calibration_ref",
            "localization_method", "missingness_description", "dependence_description",
            "provenance_refs", "uncertainty_status",
        }
        unknown = set(record) - allowed
        if unknown:
            raise ValueError(f"unknown uncertainty fields: {sorted(unknown)}")
        values = dict(record)
        declared_status = values.pop("uncertainty_status", None)
        if values.get("coordinate_error_bounds") is not None:
            values["coordinate_error_bounds"] = tuple(
                tuple(row) for row in values["coordinate_error_bounds"]
            )
        if "provenance_refs" in values:
            values["provenance_refs"] = tuple(values["provenance_refs"])
        contract = cls(**values)
        if declared_status is not None and declared_status != contract.uncertainty_status:
            raise ValueError("uncertainty_status does not match declared uncertainty fields")
        return contract

    def validate_for_points(self, points: Sequence[Sequence[float]]) -> list[str]:
        """Check only shape compatibility; TIC owns coordinate-value validation."""
        try:
            rows = list(points)
        except TypeError:
            return ["points must be a sequence"]
        errors = []
        if len(rows) != self.point_count:
            errors.append("point_count does not match supplied point cloud")
        if any(not hasattr(row, "__len__") or len(row) != self.coordinate_dimension for row in rows):
            errors.append("coordinate_dimension does not match supplied point cloud")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "point_count": self.point_count,
            "coordinate_dimension": self.coordinate_dimension,
            "coordinate_unit": self.coordinate_unit,
            "coordinate_error_bounds": (
                [list(row) for row in self.coordinate_error_bounds]
                if self.coordinate_error_bounds is not None else None
            ),
            "sampling_design": self.sampling_design,
            "sampling_scheme": self.sampling_scheme,
            "missingness": self.missingness,
            "dependence": self.dependence,
            "noise_model": self.noise_model,
            "calibration_status": self.calibration_status,
            "instrument_id": self.instrument_id,
            "calibration_ref": self.calibration_ref,
            "localization_method": self.localization_method,
            "missingness_description": self.missingness_description,
            "dependence_description": self.dependence_description,
            "provenance_refs": list(self.provenance_refs),
            "uncertainty_status": self.uncertainty_status,
        }

    @property
    def uncertainty_status(self) -> str:
        dimensions = (
            self.coordinate_error_bounds is not None,
            self.sampling_design != "unknown",
            self.sampling_scheme != "unknown",
            self.missingness != "unknown",
            self.dependence != "unknown",
            self.noise_model != "unknown",
            self.calibration_status != "unknown",
        )
        if all(dimensions):
            return "characterized"
        if any(dimensions):
            return "partial"
        return "unknown"
