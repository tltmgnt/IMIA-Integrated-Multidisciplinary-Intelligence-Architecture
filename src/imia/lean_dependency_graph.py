"""Validate direct Lean dependency exports; no authentication or proof certification."""
import json
from dataclasses import dataclass

SCHEMA = "imia.lean.direct-dependencies.v1"

@dataclass(frozen=True)
class Declaration:
    name: str
    dependencies: tuple[str, ...]
    value_available: bool

@dataclass(frozen=True)
class GraphResult:
    reachable: tuple[str, ...]
    unresolved: tuple[str, ...]
    cycles: tuple[str, ...]
    value_unavailable: tuple[str, ...]
    errors: tuple[str, ...]

def parse_export(line: str) -> Declaration:
    """Parse the JSON portion after the IMIA_DEPS marker."""
    obj = json.loads(line)
    if not isinstance(obj, dict) or set(obj) != {
        "schema", "declaration", "dependencies", "value_available"
    } or obj["schema"] != SCHEMA:
        raise ValueError("invalid export schema")
    name, deps, available = obj["declaration"], obj["dependencies"], obj["value_available"]
    if not isinstance(name, str) or not name.strip() or type(available) is not bool:
        raise ValueError("invalid declaration")
    if not isinstance(deps, list) or any(not isinstance(d, str) or not d.strip() for d in deps):
        raise ValueError("invalid dependencies")
    if len(set(deps)) != len(deps):
        raise ValueError("duplicate dependency")
    return Declaration(name, tuple(sorted(deps)), available)

def analyze_graph(root: str, declarations: tuple[Declaration, ...]) -> GraphResult:
    """Inspect reachable nodes only; missing nodes and cycles remain explicit."""
    if not isinstance(root, str) or not root.strip():
        raise ValueError("root required")
    index = {}
    errors = []
    for d in declarations:
        if d.name in index:
            errors.append("duplicate declaration: " + d.name)
        index[d.name] = d
    visited, active, missing, cycles, unavailable = set(), set(), set(), set(), set()
    stack = [(root, False)]
    while stack:
        name, exiting = stack.pop()
        if exiting:
            active.remove(name)
            visited.add(name)
        elif name in active:
            cycles.add(name)
        elif name not in visited:
            if name not in index:
                missing.add(name)
                visited.add(name)
                continue
            node = index[name]
            if not node.value_available:
                unavailable.add(name)
            active.add(name)
            stack.append((name, True))
            stack.extend((dep, False) for dep in reversed(node.dependencies))
    return GraphResult(tuple(sorted(visited)), tuple(sorted(missing)),
                       tuple(sorted(cycles)), tuple(sorted(unavailable)), tuple(errors))
