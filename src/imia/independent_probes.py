"""Independent computational paths for M46's bounded probes.

These are alternative implementations, not independently operated experiments.
Floating point comparisons use explicit tolerances; no theorem is established.
"""
import cmath
import math
import random
from imia.campaign_evidence_registry import canonical_digest

def reproduce(problem_id, config):
    """Compute selected observables without invoking the primary probe."""
    if problem_id == "riemann-hypothesis":
        n = config["cutoff"]
        return {"evaluations": [
            {"height": float(t), "partial_sum": [
                math.fsum(math.cos(t*math.log(k))/math.sqrt(k) for k in range(1,n+1)),
                math.fsum(-math.sin(t*math.log(k))/math.sqrt(k) for k in range(1,n+1))]}
            for t in config["heights"]]}
    if problem_id == "navier-stokes":
        n, steps, nu = config["cells"], config["steps"], config["viscosity"]
        dx = 2*math.pi/n
        u = [math.sin(i*dx) for i in range(n)]
        dt = min(.2*dx/max(1.,max(map(abs,u))), .2*dx*dx/nu)
        mass = math.fsum(u)*dx
        for _ in range(steps):
            u = [u[i] + dt * (-(u[(i+1)%n]**2-u[(i-1)%n]**2)/(4*dx)
                + nu*(u[(i+1)%n]+u[(i-1)%n]-2*u[i])/dx**2) for i in range(n)]
        return {"dt":dt, "initial_mass":mass, "final_mass":math.fsum(u)*dx,
                "min_value":min(u), "max_value":max(u)}
    if problem_id == "yang-mills-mass-gap":
        n, beta, seed = config["lattice_size"], config["beta"], config["seed"]
        rng = random.Random(seed)
        x = [cmath.exp(1j*rng.uniform(-math.pi,math.pi)) for _ in range(n*n)]
        y = [cmath.exp(1j*rng.uniform(-math.pi,math.pi)) for _ in range(n*n)]
        p = [(x[r*n+c]*y[r*n+(c+1)%n]*
              x[((r+1)%n)*n+c].conjugate()*y[r*n+c].conjugate()).real
             for r in range(n) for c in range(n)]
        return {"plaquette_count":n*n, "mean_plaquette":math.fsum(p)/(n*n),
                "wilson_action":beta*math.fsum(1-v for v in p)}
    if problem_id == "hodge-conjecture":
        # A filled triangle is contractible; compute ranks by nonzero minors.
        b1 = [[-1,0,-1],[1,-1,0],[0,1,1]]
        b2 = [[1],[1],[-1]]
        from itertools import combinations
        rank1 = 1 if any(v for row in b1 for v in row) else 0
        if any(b1[i][k]*b1[j][l] != b1[i][l]*b1[j][k]
               for i,j in combinations(range(3),2) for k,l in combinations(range(3),2)):
            rank1 = 2
        # Each column sums to zero, so rank cannot exceed two.
        rank2 = int(any(row[0] for row in b2))
        return {"rank_boundary_1":rank1, "rank_boundary_2":rank2,
                "chain_condition":all(sum(b1[i][k]*b2[k][0] for k in range(3))==0 for i in range(3)),
                "h1_dimension":3-rank1-rank2}
    if problem_id == "birch-swinnerton-dyer":
        a,b,limit = config["a"],config["b"],config["prime_limit"]
        data=[]
        for p in range(3,limit+1):
            if any(p%d==0 for d in range(2,math.isqrt(p)+1)) or (4*a**3+27*b*b)%p==0:
                continue
            count=1
            for x in range(p):
                rhs=(x**3+a*x+b)%p
                count += 1 if rhs==0 else (2 if pow(rhs,(p-1)//2,p)==1 else 0)
            data.append({"prime":p,"point_count":count,"a_p":p+1-count})
        return {"prime_data":data}
    if problem_id == "p-vs-np":
        n, count, seed=config["variables"],config["clauses"],config["seed"]
        rng=random.Random(seed)
        formula=[]
        for _ in range(count):
            chosen=rng.sample(range(1,n+1),3)
            formula.append([v if rng.randrange(2) else -v for v in chosen])
        from itertools import product
        satisfying=sum(all(any(bits[abs(lit)-1] == (lit>0) for lit in clause)
                           for clause in formula) for bits in product((False,True),repeat=n))
        return {"formula":formula,"assignments_examined":2**n,
                "satisfying_assignments":satisfying,"decision":"SAT" if satisfying else "UNSAT"}
    raise ValueError("unsupported campaign")


def _compare(actual, expected, atol, rtol):
    if isinstance(actual, dict):
        return isinstance(expected, dict) and all(k in expected and _compare(v,expected[k],atol,rtol) for k,v in actual.items())
    if isinstance(actual, (tuple,list)):
        return isinstance(expected,(tuple,list)) and len(actual)==len(expected) and all(
            _compare(a,b,atol,rtol) for a,b in zip(actual,expected))
    if type(actual) is float:
        return type(expected) in (float,int) and math.isclose(actual,expected,abs_tol=atol,rel_tol=rtol)
    return type(actual) is type(expected) and actual==expected


def compare_dossier(dossier, *, abs_tol=1e-9, rel_tol=1e-9):
    """Recompute selected observables and compare; not external independence."""
    if not (0 <= abs_tol <= 1e-4 and 0 <= rel_tol <= 1e-4):
        raise ValueError("tolerances must be finite and at most 1e-4")
    if dossier.get("status") != "EXECUTED":
        raise ValueError("primary probe not executed")
    result = reproduce(dossier["campaign_id"],dossier["configuration"])
    match = _compare(result,dossier["result"],abs_tol,rel_tol)
    return {"campaign_id":dossier["campaign_id"],
            "implementation_id":"imia.independent_probes:reproduce",
            "primary_implementation_id":dossier["implementation_id"],
            "configuration":dossier["configuration"],
            "observables":result,"observables_digest":canonical_digest(result),
            "primary_output_digest":canonical_digest(dossier["result"]),
            "absolute_tolerance":abs_tol,"relative_tolerance":rel_tol,
            "status":"MATCH_SELECTED_OBSERVABLES" if match else "MISMATCH",
            "independent_operator_verified":False,"full_output_match":False,
            "scientific_discovery_claim":False,"solution_claim":False,"theorem_verified":False}
