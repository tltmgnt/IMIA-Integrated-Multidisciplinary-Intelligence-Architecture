"""Validate declared assumption closure against a caller-trusted policy.

This checks structured metadata, not proof validity or runner authentication.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Assumption:
    identity: str
    dependencies: tuple[str, ...] = ()

@dataclass(frozen=True)
class ClosureResult:
    accepted: bool
    reachable: tuple[str, ...]
    errors: tuple[str, ...]

def check_closure(roots: tuple[str, ...], nodes: tuple[Assumption, ...],
                  trusted: frozenset[str]) -> ClosureResult:
    """Check all reachable assumptions; reject missing, cyclic or untrusted nodes."""
    errors = []
    index = {}
    for node in nodes:
        if not node.identity.strip():
            errors.append("empty identity")
        if node.identity in index:
            errors.append("duplicate: " + node.identity)
        index[node.identity] = node
    if not roots:
        errors.append("missing roots")
    visited, active = set(), set()
    # Iterative DFS avoids recursion limits on long dependency chains.
    stack = [(root, False) for root in reversed(roots)]
    while stack:
        identity, exiting = stack.pop()
        if exiting:
            active.remove(identity)
            visited.add(identity)
            continue
        if identity in active:
            errors.append("cycle: " + identity)
            continue
        if identity in visited:
            continue
        if identity not in index:
            errors.append("missing: " + identity)
            visited.add(identity)
            continue
        if identity not in trusted:
            errors.append("untrusted: " + identity)
        active.add(identity)
        stack.append((identity, True))
        stack.extend((dep, False) for dep in reversed(index[identity].dependencies))
    return ClosureResult(not errors, tuple(sorted(visited)), tuple(errors))
