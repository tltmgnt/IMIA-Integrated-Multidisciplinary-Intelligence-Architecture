"""Prototype dependency gate for locally supplied evidence snapshots.

Not an authenticated registry or a scientific validation engine.
"""
from .integration_acceptance import check_audit, digest
from .workflow import run_problem


def assess(nodes, target):
    """Evaluate a snapshot of nodes with pinned dependency content digests.

    Each node has artifact (IMIA run artifact), dependencies (id -> digest
    of the dependency artifact), and review ('approved' or 'pending').
    """
    errors = []
    visited = set()
    active = set()

    def visit(name):
        if name in active:
            errors.append("cycle: " + name)
            return
        if name in visited:
            return
        if name not in nodes:
            errors.append("missing node: " + name)
            return
        node = nodes[name]
        if not isinstance(node, dict):
            errors.append("invalid node: " + name)
            return
        active.add(name)
        artifact = node.get("artifact")
        if not check_audit(artifact):
            errors.append("invalid artifact: " + name)
        elif artifact.get("verification", {}).get("status") != "PASS":
            errors.append("verification not passed: " + name)
        if node.get("review") != "approved":
            errors.append("review not approved: " + name)
        deps = node.get("dependencies")
        if not isinstance(deps, dict):
            errors.append("invalid dependencies: " + name)
        else:
            for dep, pinned in deps.items():
                if not isinstance(dep, str) or not dep:
                    errors.append("invalid dependency: " + name)
                    continue
                other = nodes.get(dep)
                if isinstance(other, dict) and check_audit(other.get("artifact")):
                    if digest(other["artifact"]) != pinned:
                        errors.append("stale dependency: " + name + " -> " + dep)
                visit(dep)
        active.remove(name)
        visited.add(name)

    if not isinstance(nodes, dict) or not isinstance(target, str) or not target:
        errors.append("invalid registry or target")
    else:
        visit(target)
    return {"schema": "imia.dependency-gate/0.1", "target": target,
            "status": "BLOCKED" if errors else "ELIGIBLE_FOR_HUMAN_REVIEW",
            "errors": errors, "checked_nodes": sorted(visited),
            "scientific_validation": False}


def run_and_assess(problem, nodes, node_id, dependencies):
    """Run the existing workflow and assess a new pending-review node."""
    if node_id in nodes:
        raise ValueError("node already exists")
    artifact = run_problem(problem)
    updated = dict(nodes)
    updated[node_id] = {"artifact": artifact, "dependencies": dict(dependencies),
                        "review": "pending"}
    return updated, assess(updated, node_id)
