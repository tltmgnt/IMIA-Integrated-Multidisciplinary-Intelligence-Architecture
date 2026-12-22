"""Read-only structural planning for a proof-obligation dependency graph."""
from dataclasses import dataclass
from .proof_obligations import Obligation, validate_registry


@dataclass(frozen=True)
class Frontier:
    root: str
    reachable: tuple[str, ...]
    layers: tuple[tuple[str, ...], ...]
    critical_depth: int
    proof_validity: str = "NOT_ASSESSED"


def analyze_frontier(items: list[Obligation], root: str) -> Frontier:
    """Order reachable obligations by dependency depth, leaves first.

    Layers are structural work batches, not proof acceptance or execution
    permissions. No obligation state or evidence is changed.
    """
    validate_registry(items)
    by_id = {item.id: item for item in items}
    if root not in by_id:
        raise ValueError("unknown root")
    depths = {}

    def depth(key):
        if key not in depths:
            deps = by_id[key].dependencies
            depths[key] = 1 + max((depth(dep) for dep in deps), default=-1)
        return depths[key]

    maximum = depth(root)
    layers = tuple(tuple(sorted(k for k, d in depths.items() if d == n))
                   for n in range(maximum + 1))
    return Frontier(root, tuple(sorted(depths)), layers, maximum)
