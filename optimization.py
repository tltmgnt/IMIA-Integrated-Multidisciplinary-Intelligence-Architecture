"""Finite integer reference solver with strict state budget."""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class IntegerProblem:
    bounds: dict[str, tuple[int, int]]
    objective: dict[str, int]
    constraints: tuple[tuple[dict[str, int], str, int], ...] = ()
    maximize: bool = False

def solve_exhaustive(problem: IntegerProblem, *, state_budget: int = 100_000) -> dict:
    names = list(problem.bounds)
    if not names or set(problem.objective) - set(names): raise ValueError("invalid variable/objective definitions")
    ranges = []
    states = 1
    for name in names:
        lo, hi = problem.bounds[name]
        if not isinstance(lo, int) or not isinstance(hi, int) or lo > hi: raise ValueError("bounds must be ordered integers")
        ranges.append(range(lo, hi + 1)); states *= hi - lo + 1
    if states > state_budget: raise ValueError(f"state budget exceeded: {states} > {state_budget}")
    best = None
    for values in product(*ranges):
        x = dict(zip(names, values))
        feasible = True
        for coeffs, op, rhs in problem.constraints:
            if set(coeffs) - set(names): raise ValueError("constraint references unknown variable")
            lhs = sum(c * x[k] for k, c in coeffs.items())
            ok = {"<=": lhs <= rhs, ">=": lhs >= rhs, "==": lhs == rhs}.get(op)
            if ok is None: raise ValueError(f"unsupported operator: {op}")
            if not ok: feasible = False; break
        if feasible:
            score = sum(c * x[k] for k, c in problem.objective.items())
            if best is None or (score > best[0] if problem.maximize else score < best[0]): best = (score, x)
    return {"status": "optimal" if best else "infeasible", "objective": best[0] if best else None,
            "solution": best[1] if best else None, "enumerated_states": states,
            "scope": "exact only over the declared finite integer search space"}
