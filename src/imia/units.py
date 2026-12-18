"""Small explicit SI unit registry and dimensional consistency checks.

This intentionally limited registry is a safe foundation, not a replacement
for a mature units package or full domain ontology.
"""
from dataclasses import dataclass
import math

# Dimension order: mass, length, time, electric current, temperature, amount, luminous intensity.
@dataclass(frozen=True)
class Unit:
    symbol: str
    scale: float
    dimensions: tuple[int, int, int, int, int, int, int]

UNITS = {
    "1": Unit("1", 1.0, (0,0,0,0,0,0,0)),
    "m": Unit("m", 1.0, (0,1,0,0,0,0,0)),
    "km": Unit("km", 1000.0, (0,1,0,0,0,0,0)),
    "cm": Unit("cm", 0.01, (0,1,0,0,0,0,0)),
    "s": Unit("s", 1.0, (0,0,1,0,0,0,0)),
    "min": Unit("min", 60.0, (0,0,1,0,0,0,0)),
    "h": Unit("h", 3600.0, (0,0,1,0,0,0,0)),
    "kg": Unit("kg", 1.0, (1,0,0,0,0,0,0)),
    "g": Unit("g", 0.001, (1,0,0,0,0,0,0)),
    "K": Unit("K", 1.0, (0,0,0,0,1,0,0)),
    "A": Unit("A", 1.0, (0,0,0,1,0,0,0)),
    "mol": Unit("mol", 1.0, (0,0,0,0,0,1,0)),
    "cd": Unit("cd", 1.0, (0,0,0,0,0,0,1)),
    "N": Unit("N", 1.0, (1,1,-2,0,0,0,0)),
    "J": Unit("J", 1.0, (1,2,-2,0,0,0,0)),
    "W": Unit("W", 1.0, (1,2,-3,0,0,0,0)),
    "Pa": Unit("Pa", 1.0, (1,-1,-2,0,0,0,0)),
}

@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str

    def validate(self):
        if not math.isfinite(self.value):
            raise ValueError("quantity value must be finite")
        if self.unit not in UNITS:
            raise ValueError(f"unsupported unit: {self.unit}")
        return self

    def to(self, target_unit: str) -> "Quantity":
        self.validate()
        if target_unit not in UNITS:
            raise ValueError(f"unsupported target unit: {target_unit}")
        source, target = UNITS[self.unit], UNITS[target_unit]
        if source.dimensions != target.dimensions:
            raise ValueError(f"incompatible dimensions: {self.unit} and {target_unit}")
        return Quantity(self.value * source.scale / target.scale, target_unit)

def require_compatible(*quantities: Quantity) -> tuple[int, ...]:
    if not quantities:
        raise ValueError("at least one quantity is required")
    for quantity in quantities:
        quantity.validate()
    dimensions = UNITS[quantities[0].unit].dimensions
    if any(UNITS[q.unit].dimensions != dimensions for q in quantities[1:]):
        raise ValueError("quantities have incompatible dimensions")
    return dimensions
