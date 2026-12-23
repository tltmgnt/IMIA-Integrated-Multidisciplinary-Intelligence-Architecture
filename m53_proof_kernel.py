"""M53: small propositional Hilbert proof kernel (not a general theorem prover).

Formulas are atoms (nonempty strings) or ["implies", A, B].
Rules: declared premise, K, S, and modus ponens. References are zero-based.
"""
from dataclasses import dataclass


def formula(x, depth=0):
    if depth > 64:
        raise ValueError("formula too deep")
    if isinstance(x, str) and x.strip():
        return x
    if isinstance(x, (list, tuple)) and len(x) == 3 and x[0] == "implies":
        return ("implies", formula(x[1], depth+1), formula(x[2], depth+1))
    raise ValueError("invalid formula")


def imp(a, b):
    return ("implies", a, b)


@dataclass(frozen=True)
class Result:
    status: str
    checked_steps: int
    reason: str


def verify(premises, goal, steps):
    """Check a certificate against caller-supplied premises and goal.

    Each step is a dict with 'rule' and 'formula'; premise steps refer to
    'index', MP steps to 'antecedent' and 'implication' earlier step indices.
    K and S are checked by matching their axiom schemas.
    """
    n = 0
    try:
        if not isinstance(premises, (list, tuple)) or not isinstance(steps, (list, tuple)):
            raise ValueError("expected sequences")
        if len(steps) > 10000:
            raise ValueError("certificate too large")
        ps = [formula(p) for p in premises]
        target = formula(goal)
        checked = []
        def index(i, seq):
            if type(i) is not int or not 0 <= i < len(seq):
                raise ValueError("invalid reference")
            return seq[i]
        for step in steps:
            f = formula(step["formula"])
            rule = step["rule"]
            if rule == "premise":
                if f != index(step["index"], ps):
                    raise ValueError("premise mismatch")
            elif rule == "K":
                # A -> (B -> A)
                if not (isinstance(f, tuple) and isinstance(f[2], tuple)
                        and f[1] == f[2][2]):
                    raise ValueError("invalid K instance")
            elif rule == "S":
                # (A -> (B -> C)) -> ((A -> B) -> (A -> C))
                if not isinstance(f, tuple):
                    raise ValueError("invalid S instance")
                left, right = f[1], f[2]
                if not (isinstance(left, tuple) and isinstance(left[2], tuple)
                        and isinstance(right, tuple) and isinstance(right[1], tuple)
                        and isinstance(right[2], tuple)
                        and left[1] == right[1][1] == right[2][1]
                        and left[2][1] == right[1][2]
                        and left[2][2] == right[2][2]):
                    raise ValueError("invalid S instance")
            elif rule == "mp":
                a = index(step["antecedent"], checked)
                arrow = index(step["implication"], checked)
                if not (isinstance(arrow, tuple) and arrow[1] == a and arrow[2] == f):
                    raise ValueError("invalid modus ponens")
            else:
                raise ValueError("unsupported rule")
            checked.append(f)
            n += 1
        if not checked or checked[-1] != target:
            return Result("INCOMPLETE", n, "final step does not establish goal")
        return Result("CHECKED", n, "derivation checked relative to declared premises")
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        return Result("REJECTED", n, str(exc))
