"""Bounded integration acceptance checks for the existing workflow."""
from copy import deepcopy
from hashlib import sha256
import json
from .workflow import run_problem, WorkflowError


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def check_audit(artifact):
    """Check internal consistency; not authentication of the artifact."""
    if not isinstance(artifact, dict):
        return False
    try:
        data = deepcopy(artifact)
        claimed = data.pop("artifact_digest")
        if digest(data) != claimed or digest(data["problem"]) != data["problem_digest"]:
            return False
        previous = "0" * 64
        events = data["audit"]["events"]
        expected = ["PROBLEM_REGISTERED", "METHOD_SELECTED", "CANDIDATE_GENERATED", "CANDIDATE_VERIFIED"]
        if [e["event_type"] for e in events] != expected:
            return False
        for i, event in enumerate(events, 1):
            event = dict(event)
            current = event.pop("event_digest")
            if event["sequence"] != i or event["previous_digest"] != previous or digest(event) != current:
                return False
            previous = current
        return previous == data["audit"]["head_digest"]
    except (KeyError, TypeError, ValueError):
        return False


def example():
    return {"problem_id": "ivsae-example", "title": "Bounded acceptance fixture",
            "variables": {"x": {"min": 0, "max": 3}},
            "objective": {"sense": "max", "coefficients": {"x": 2}},
            "constraints": [{"name": "limit", "coefficients": {"x": 1}, "sense": "<=", "rhs": 2}]}


def run_acceptance():
    """Run local deterministic fixtures, not scientific certification."""
    results = []
    def record(name, passed):
        results.append({"check": name, "passed": bool(passed)})
    p = example()
    a = run_problem(p)
    record("candidate_and_verification", a["candidate"]["assignment"] == {"x": 2}
           and a["candidate"]["objective_value"] == 4 and a["verification"]["status"] == "PASS")
    record("audit_consistency", check_audit(a))
    changed = deepcopy(a)
    changed["candidate"]["objective_value"] = 999
    record("tamper_detection", not check_audit(changed))
    impossible = deepcopy(p)
    impossible["constraints"][0]["rhs"] = -1
    b = run_problem(impossible)
    record("infeasible_not_validated", b["candidate"]["assignment"] is None
           and b["verification"]["status"] == "INFEASIBLE" and check_audit(b))
    try:
        run_problem(p, max_states=1)
    except WorkflowError:
        record("budget_fail_closed", True)
    else:
        record("budget_fail_closed", False)
    return {"schema": "imia.ivsae/0.1", "scope": "bounded integer workflow fixtures only",
            "checks": results, "passed": all(r["passed"] for r in results),
            "limitations": ["No independent scientific reproduction", "No authentication of audit history",
                            "No six-campaign or temporal integration tested"]}
