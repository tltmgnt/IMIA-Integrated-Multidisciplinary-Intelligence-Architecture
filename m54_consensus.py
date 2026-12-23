"""M54: bounded semantic cross-check for M53 implication certificates."""
from dataclasses import dataclass
from itertools import product
from m53_proof_kernel import formula, verify


@dataclass(frozen=True)
class SemanticResult:
    status: str
    assignments_checked: int
    counterexample: tuple = ()


def semantic_check(premises, goal, max_atoms=12):
    """Check entailment by exhaustive truth table, not certificate validity."""
    if type(max_atoms) is not int or not 0 <= max_atoms <= 16:
        raise ValueError("max_atoms must be an integer in [0,16]")
    if not isinstance(premises, (list, tuple)):
        raise ValueError("premises must be a sequence")
    ps = [formula(p) for p in premises]
    target = formula(goal)
    atoms = set()

    def collect(f):
        if isinstance(f, str):
            atoms.add(f)
        else:
            collect(f[1])
            collect(f[2])

    for f in ps + [target]:
        collect(f)
    names = sorted(atoms)
    if len(names) > max_atoms:
        return SemanticResult("INCONCLUSIVE", 0)

    def evaluate(f, env):
        if isinstance(f, str):
            return env[f]
        return not evaluate(f[1], env) or evaluate(f[2], env)

    count = 0
    for values in product((False, True), repeat=len(names)):
        env = dict(zip(names, values))
        count += 1
        if all(evaluate(p, env) for p in ps) and not evaluate(target, env):
            return SemanticResult("COUNTEREXAMPLE", count, tuple(zip(names, values)))
    return SemanticResult("ENTAILED", count)


@dataclass(frozen=True)
class ConsensusResult:
    status: str
    syntactic: str
    semantic: str


def assess(premises, goal, steps, max_atoms=12):
    """No automatic promotion to independently reproduced or general proof."""
    syntactic = verify(premises, goal, steps).status
    try:
        semantic = semantic_check(premises, goal, max_atoms).status
    except (ValueError, TypeError, RecursionError):
        semantic = "INVALID"
    if semantic == "COUNTEREXAMPLE" and syntactic == "CHECKED":
        status = "DISAGREEMENT"
    elif syntactic == "CHECKED" and semantic == "ENTAILED":
        status = "CROSS_CHECKED"
    elif semantic == "INCONCLUSIVE":
        status = "INCONCLUSIVE"
    else:
        status = "NOT_ACCEPTED"
    return ConsensusResult(status, syntactic, semantic)
