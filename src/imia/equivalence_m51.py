"""Finite CNF to clique bridge. Not a proof of any Millennium problem."""
from itertools import combinations, product

def validate(cnf):
    if not isinstance(cnf, list) or any(not isinstance(c, list) for c in cnf):
        raise ValueError("expected list of clauses")
    if any(type(x) is not int or x == 0 for c in cnf for x in c):
        raise ValueError("literals must be nonzero integers")

def transform(cnf):
    validate(cnf)
    vertices = [(i, j, x) for i, c in enumerate(cnf) for j, x in enumerate(c)]
    edges = {(a,b) for a,b in combinations(range(len(vertices)), 2)
             if vertices[a][0] != vertices[b][0] and vertices[a][2] != -vertices[b][2]}
    return vertices, edges, len(cnf)

def satisfies(cnf, assignment):
    return all(any(assignment.get(abs(x)) == (x > 0) for x in c) for c in cnf)

def encode(cnf, assignment):
    if not satisfies(cnf, assignment):
        raise ValueError("not satisfying")
    vertices, _, _ = transform(cnf)
    chosen = []
    for i in range(len(cnf)):
        chosen.append(next(v for v, (cl, _, x) in enumerate(vertices)
                           if cl == i and assignment.get(abs(x)) == (x > 0)))
    return chosen

def decode(cnf, clique):
    vertices, edges, k = transform(cnf)
    if len(clique) != k or len(set(clique)) != k or any(type(v) is not int or not 0 <= v < len(vertices) for v in clique):
        raise ValueError("invalid vertices")
    if any(tuple(sorted((a,b))) not in edges for a,b in combinations(clique, 2)):
        raise ValueError("not a clique")
    assignment = {abs(vertices[v][2]): vertices[v][2] > 0 for v in clique}
    if not satisfies(cnf, assignment):
        raise AssertionError("decoder failed")
    return assignment

def finite_check(cnf):
    vertices, edges, k = transform(cnf)
    variables = sorted({abs(x) for c in cnf for x in c})
    sat = any(satisfies(cnf, dict(zip(variables, vals)))
              for vals in product((False, True), repeat=len(variables)))
    clique = any(all((a,b) in edges for a,b in combinations(vs, 2))
                 for vs in combinations(range(len(vertices)), k))
    return {"sat": sat, "clique": clique, "match": sat == clique}

def assurance(*, specification=False, reduction_proof=False, formal_check=False,
              independent_reproduction=False):
    # Caller-supplied flags are a gate model, not authenticated evidence.
    gates = dict(specification=specification, reduction_proof=reduction_proof,
                 formal_check=formal_check, independent_reproduction=independent_reproduction)
    return {"scope": "CNF-SAT to CLIQUE", "gates": gates,
            "status": "ELIGIBLE_FOR_REVIEW" if all(v is True for v in gates.values()) else "BLOCKED"}
