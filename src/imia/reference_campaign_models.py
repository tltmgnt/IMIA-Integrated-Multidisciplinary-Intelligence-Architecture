"""Alternative finite reference formulations for IMIA's six bounded campaigns.

No candidate-model imports are used. This is a second code path, not evidence
of independent authorship, external review, or theorem-level correctness.
"""
from __future__ import annotations
import itertools, math, random
from fractions import Fraction


def _riemann(x):
    sigma=float(x.get("real_part",.5)); n=int(x.get("N",4096))
    rows=[]
    for t in map(float,x.get("heights",(10.,20.))):
        def eta(m):
            real=[]; imag=[]
            for k in range(1,m+1):
                a=-t*math.log(k); v=k**(-sigma)*(1 if k%2 else -1)
                real.append(v*math.cos(a)); imag.append(v*math.sin(a))
            return complex(math.fsum(real),math.fsum(imag))
        den=1-2**(1-sigma)*complex(math.cos(-t*math.log(2)),math.sin(-t*math.log(2)))
        z1,z2=eta(n)/den,eta(2*n)/den
        rows.append({"t":t,"magnitude_2N":round(abs(z2),9),
                     "successive_difference":round(abs(z2-z1),9)})
    return {"samples":rows,"method":"trigonometric compensated sums"}


def _project(v,k):
    d=sum(a*a for a in k); dot=sum(k[i]*v[i] for i in range(3))
    return tuple(v[i]-k[i]*dot/d for i in range(3))


def _navier(x):
    modes=tuple(k for k in itertools.product((-1,0,1),repeat=3) if k!=(0,0,0))
    rng=random.Random(int(x.get("seed",20261224))); u={}
    for k in modes:
        neg=tuple(-a for a in k)
        if k>neg:
            v=_project(tuple(complex(rng.uniform(-.01,.01),rng.uniform(-.01,.01)) for _ in range(3)),k)
            u[k]=v; u[neg]=tuple(a.conjugate() for a in v)
    def rhs(k):
        c=[0j]*3
        for p in modes:
            q=tuple(k[i]-p[i] for i in range(3))
            if q not in u: continue
            adv=sum(q[i]*u[p][i] for i in range(3))
            for j in range(3): c[j]+=1j*adv*u[q][j]
        c=_project(tuple(c),k); lap=sum(a*a for a in k)
        nu=float(x.get("viscosity",.1))
        return tuple(-nu*lap*u[k][j]-c[j] for j in range(3))
    before=math.fsum(abs(z)**2 for v in u.values() for z in v)
    du={k:rhs(k) for k in modes}; dt=float(x.get("dt",1e-3))
    v={k:tuple(u[k][j]+dt*du[k][j] for j in range(3)) for k in modes}
    after=math.fsum(abs(z)**2 for a in v.values() for z in a)
    div=max(abs(sum(k[j]*v[k][j] for j in range(3))) for k in modes)
    return {"fourier_modes":len(modes),"energy_before":round(before,10),
            "energy_after":round(after,10),"max_divergence_residual":round(div,10),
            "method":"explicit mode convolution and compensated energy sum"}


def _mm(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(2)) for j in range(2)) for i in range(2))
def _dag(a):
    return tuple(tuple(a[j][i].conjugate() for j in range(2)) for i in range(2))
def _matrix(q):
    w,a,b,c=q
    return ((complex(w,c),complex(a,b)),(complex(-a,b),complex(w,-c)))


def _yang(x):
    side=int(x.get("side_length",2)); theta=float(x.get("rotation_angle",.2))
    sites=tuple(itertools.product(range(side),repeat=4)); I=((1+0j,0j),(0j,1+0j))
    links={(s,d):I for s in sites for d in range(4)}
    links[((0,0,0,0),0)]=_matrix((math.cos(theta),math.sin(theta),0.,0.))
    def shift(s,d):
        v=list(s); v[d]=(v[d]+1)%side; return tuple(v)
    action=0.; count=0
    for s in sites:
        for a in range(4):
            for b in range(a+1,4):
                sa,sb=shift(s,a),shift(s,b)
                p=_mm(_mm(_mm(links[(s,a)],links[(sa,b)]),_dag(links[(sb,a)])),_dag(links[(s,b)]))
                action+=1-.5*(p[0][0]+p[1][1]).real; count+=1
    err=0.
    for u in links.values():
        v=_mm(u,_dag(u))
        err=max(err,max(abs(v[i][j]-(1 if i==j else 0)) for i in range(2) for j in range(2)))
    return {"plaquette_count":count,"wilson_action":round(action,10),
            "max_su2_unitarity_norm_error":round(err,10),"method":"SU(2) complex matrix traces"}


def _hodge(x):
    a,b=(Fraction(str(v)) for v in x.get("target",("2/3","5/7")))
    # The two fiber divisor classes are the coordinate basis of H^2(P1xP1,Q).
    recovered=(a*1+b*0,a*0+b*1)
    return {"target_class":[str(a),str(b)],"algebraic_cycle_classes":[["1","0"],["0","1"]],
            "cycle_span_contains_target":recovered==(a,b),"hodge_type":"(1,1)",
            "method":"exact rational coordinates in divisor basis"}


def _bsd(x):
    rows=[]
    for p in map(int,x.get("primes",(3,5,7,11,13,17,19))):
        roots={}
        for y in range(p): roots[y*y%p]=roots.get(y*y%p,0)+1
        affine=sum(roots.get((v*v*v-v)%p,0) for v in range(p))
        points=affine+1
        rows.append({"prime":p,"points_including_infinity":points,"a_p":p+1-points})
    return {"local_factors":rows,"method":"quadratic-residue multiplicity table"}


def _sat(x):
    rows=[]
    for n in map(int,x.get("variable_counts",(4,6,8,10,12))):
        clauses=tuple((i,(i+1)%n,(i+2)%n) for i in range(n)); witnesses=[]
        for mask in range(1<<n):
            bits=tuple(bool(mask>>j&1) for j in range(n))
            if all(bits[a] or bits[b] or not bits[c] for a,b,c in clauses): witnesses.append(bits)
        rows.append({"variables":n,"clauses":n,"assignments_examined":1<<n,
            "satisfying_assignments":len(witnesses),
            "first_witness":list(witnesses[0]) if witnesses else None,
            "witnesses_verified":all(all(bits[a] or bits[b] or not bits[c] for a,b,c in clauses) for bits in witnesses)})
    return {"instances":rows,"method":"integer bitmask enumeration"}


_RUNNERS={"riemann-hypothesis":_riemann,"navier-stokes":_navier,
          "yang-mills-mass-gap":_yang,"hodge-conjecture":_hodge,
          "birch-swinnerton-dyer":_bsd,"p-vs-np":_sat}


def run_reference_campaign(problem_id: str, inputs: dict) -> dict:
    """Run the separate reference path for one frozen bounded fixture."""
    try: runner=_RUNNERS[problem_id]
    except KeyError as exc: raise KeyError(f"unknown reference campaign: {problem_id}") from exc
    return runner(dict(inputs))


def list_reference_campaigns() -> tuple[str,...]:
    return tuple(_RUNNERS)
