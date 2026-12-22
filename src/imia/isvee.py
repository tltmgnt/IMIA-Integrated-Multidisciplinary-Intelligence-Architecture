"""ISVEE: bounded local reimplementation, not independent institutional validation."""
from .workflow import validate_problem
from .integration_acceptance import check_audit, digest


def reproduce(artifact, max_states=100000):
    """Recompute optimum by recursive traversal with separate arithmetic."""
    result = {"schema": "imia.isvee/0.1", "status": "BLOCKED",
              "scientific_validation": False, "independent_institution": False,
              "errors": [], "checks": {}}
    if not check_audit(artifact):
        result["errors"].append("artifact audit inconsistent")
        return result
    p = artifact["problem"]
    errors = validate_problem(p, max_states)
    if errors:
        result["errors"].extend(errors)
        return result
    result["artifact_digest"] = digest(artifact)
    result["problem_digest"] = digest(p)
    names = sorted(p["variables"])
    best = None
    feasible = 0
    visited = 0
    def visit(i, values):
        nonlocal best, feasible, visited
        if i < len(names):
            bounds = p["variables"][names[i]]
            for value in range(bounds["min"], bounds["max"] + 1):
                visit(i + 1, values + [value])
            return
        visited += 1
        assignment = dict(zip(names, values))
        for c in p.get("constraints", []):
            lhs = 0
            for n, coefficient in c["coefficients"].items():
                lhs += coefficient * assignment[n]
            rhs, sense = c["rhs"], c["sense"]
            if (sense == "<=" and lhs > rhs or sense == ">=" and lhs < rhs
                    or sense == "==" and lhs != rhs):
                return
        feasible += 1
        value = 0
        for n, coefficient in p["objective"]["coefficients"].items():
            value += coefficient * assignment[n]
        if best is None or (value < best if p["objective"]["sense"] == "min" else value > best):
            best = value
    visit(0, [])
    result["checks"]["states_visited"] = visited
    result["checks"]["feasible_count"] = feasible
    result["checks"]["optimum"] = best
    c = artifact.get("candidate", {})
    assignment = c.get("assignment")
    valid = False
    if best is None:
        valid = (assignment is None and c.get("objective_value") is None
                 and c.get("status") == "NO_FEASIBLE_SOLUTION")
    elif isinstance(assignment, dict) and set(assignment) == set(names):
        valid = all(type(assignment[n]) is int and p["variables"][n]["min"] <= assignment[n]
                    <= p["variables"][n]["max"] for n in names)
        if valid:
            for constraint in p.get("constraints", []):
                lhs = sum(v * assignment[n] for n, v in constraint["coefficients"].items())
                rhs = constraint["rhs"]
                if not {"<=": lhs <= rhs, ">=": lhs >= rhs, "==": lhs == rhs}[constraint["sense"]]:
                    valid = False
            valid = (valid and c.get("status") == "CANDIDATE"
                     and type(c.get("objective_value")) is int
                     and c["objective_value"] == best
                     and sum(v * assignment[n] for n, v in p["objective"]["coefficients"].items()) == best)
    result["checks"]["candidate_matches"] = valid
    if not valid:
        result["errors"].append("candidate disagrees with recomputed optimum or feasibility")
    else:
        result["status"] = "LOCAL_REPRODUCTION_PASS" if best is not None else "LOCAL_INFEASIBILITY_CONFIRMED"
    return result


def assess_validation(registry, node, max_states=100000):
    """Evaluate a registry snapshot; never promote local results to scientific validation."""
    gate = registry.evaluate(node)
    if gate["status"] != "ELIGIBLE_FOR_HUMAN_REVIEW":
        return {"status": "BLOCKED", "gate": gate, "scientific_validation": False}
    snapshot = registry.snapshot()
    # Recheck after snapshot to avoid relying on an earlier gate decision.
    from .dependency_gate import assess
    current = assess(snapshot, node)
    closure = registry._closure(snapshot, node)
    if current["status"] != "ELIGIBLE_FOR_HUMAN_REVIEW" or any(snapshot[n]["stale"] for n in closure):
        return {"status": "BLOCKED", "gate": current, "scientific_validation": False}
    report = reproduce(snapshot[node]["artifact"], max_states)
    return {"status": report["status"], "report": report, "gate": current,
            "registry_version": snapshot[node]["version"], "scientific_validation": False,
            "required": ["independent external reproduction", "evidence sufficiency review",
                         "temporal validity review", "authorized governance approval"]}
