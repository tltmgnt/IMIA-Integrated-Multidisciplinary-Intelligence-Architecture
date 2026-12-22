"""Milestone 233: bounded computational reference probes for six research campaigns."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction
import hashlib, itertools, json, math

CAMPAIGNS=("riemann_hypothesis","p_vs_np","navier_stokes","yang_mills","birch_swinnerton_dyer","hodge_conjecture")
INVARIANT={"proof_validity":"NOT_VERIFIED","theorem_resolution":"NOT_ASSESSED","claim_state_mutated":False}
def _json(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def _sha(x): return hashlib.sha256(_json(x).encode()).hexdigest()

@dataclass(frozen=True)
class ProbeResult:
    campaign_id:str; probe_id:str; parameters:dict; output:dict
    operation_count:int; operation_limit:int; status:str; limitations:tuple[str,...]; result_sha256:str
@dataclass(frozen=True)
class CampaignDossier:
    campaign_id:str; status:str; probe:ProbeResult; findings:tuple[str,...]
    next_research_actions:tuple[str,...]; evidence_state:str; independent_reproduction:str
@dataclass(frozen=True)
class ResearchCycleResults:
    run_id:str; created_at:str; campaign_dossiers:tuple[CampaignDossier,...]
    campaign_count:int; completed_campaign_ids:tuple[str,...]; failed_campaign_ids:tuple[str,...]
    results_sha256:str; proof_validity:str; theorem_resolution:str; claim_state_mutated:bool

def _positive(n,name):
    if not isinstance(n,int) or isinstance(n,bool) or not 1<=n<=1000000: raise ValueError(name+" must be 1..1000000")

def _rh(limit):
    n=min(limit,100000); v=math.fsum(1/(k*k) for k in range(1,n+1))
    return {"terms":n},{"partial_sum":v,"known_limit":math.pi**2/6,"absolute_truncation_gap":math.pi**2/6-v},n,("Only evaluates the convergent series at s=2; does not locate nontrivial zeros or prove RH.",)
def _pnp(limit):
    clauses=((1,-2,3),(-1,2),(-3,2)); sat=[]
    for bits in itertools.product((False,True),repeat=3):
        lit=lambda v: bits[abs(v)-1] if v>0 else not bits[abs(v)-1]
        if all(any(lit(v) for v in c) for c in clauses): sat.append("".join("1" if x else "0" for x in bits))
    return {"variables":3,"clauses":clauses},{"assignments_examined":8,"satisfying_assignments":sat,"satisfiable":bool(sat)},8,("One tiny 3-CNF instance only; no general complexity lower bound or P-vs-NP result.",)
def _ns(limit):
    n=min(max(8,limit//4),128); alpha,dt,steps=.1,.2,10
    u=[math.sin(2*math.pi*i/n) for i in range(n)]; e0=math.fsum(x*x for x in u)/n
    for _ in range(steps): u=[u[i]+alpha*dt*(u[(i-1)%n]-2*u[i]+u[(i+1)%n])*n*n for i in range(n)]
    e1=math.fsum(x*x for x in u)/n
    return {"grid_points":n,"diffusivity":alpha,"time_step":dt,"steps":steps},{"initial_mean_square_energy":e0,"final_mean_square_energy":e1,"energy_nonincreasing":e1<=e0},n*steps,("One-dimensional periodic heat equation, not incompressible Navier-Stokes or a regularity proof.",)
def _ym(limit):
    n=min(limit,4096); a=[1-math.cos(2*math.pi*i/n) for i in range(n)]
    return {"coupling":1.0,"angle_samples":n},{"minimum_action":min(a),"maximum_action":max(a),"sampled_action_mean":math.fsum(a)/n},n,("Finite compact U(1) single-plaquette toy model, not four-dimensional non-Abelian Yang-Mills or a mass-gap result.",)
def _bsd(limit):
    ps=(5,7,11,13,17,19,23,29,31,37)[:max(1,min(10,limit//40))]
    counts={str(p):sum(1 for x in range(p) for y in range(p) if (y*y-x*x*x+x)%p==0)+1 for p in ps}
    return {"curve":"y^2=x^3-x","primes":ps},{"point_counts_including_infinity":counts,"trace_values":{p:int(p)+1-c for p,c in counts.items()}},sum(p*p for p in ps),("Exact finite-field point counts only; do not establish analytic rank or BSD.",)
def _hodge(limit):
    m=[[Fraction(1),Fraction(0),Fraction(1)],[Fraction(0),Fraction(1),Fraction(1)],[Fraction(1),Fraction(1),Fraction(2)]]
    a=[r[:] for r in m]; rank=0
    for c in range(3):
        p=next((i for i in range(rank,3) if a[i][c]),None)
        if p is None: continue
        a[rank],a[p]=a[p],a[rank]; q=a[rank][c]; a[rank]=[x/q for x in a[rank]]
        for i in range(3):
            if i!=rank and a[i][c]:
                q=a[i][c]; a[i]=[a[i][j]-q*a[rank][j] for j in range(3)]
        rank+=1
    return {"matrix":[[str(x) for x in r] for r in m]},{"exact_matrix_rank":rank,"nullity":3-rank},9,("Exact rank of one synthetic rational matrix, not an algebraic-cycle computation or Hodge result.",)
_PROBES=dict(zip(CAMPAIGNS,(_rh,_pnp,_ns,_ym,_bsd,_hodge)))
_NEXT=("Extend to validated high-precision zeta zero isolation.","Expand SAT families and independently verify reductions/certificates.","Build validated incompressible solvers and convergence studies.","Develop non-Abelian lattice observables and scaling controls.","Compare exact counts with independent L-series and rank calculations.","Connect exact algebra to explicit varieties and certified cycle-class maps.")

def run_campaign_probe(campaign_id,*,operation_limit=10000):
    if campaign_id not in _PROBES: raise ValueError("unknown campaign")
    _positive(operation_limit,"operation_limit")
    params,out,ops,limits=_PROBES[campaign_id](operation_limit)
    if ops>operation_limit: raise RuntimeError("operation budget exceeded")
    fields=dict(campaign_id=campaign_id,probe_id="bounded-reference-"+campaign_id,parameters=params,output=out,operation_count=ops,operation_limit=operation_limit,status="COMPLETED",limitations=limits)
    return ProbeResult(**fields,result_sha256=_sha(fields))

def run_six_campaign_research_cycle(*,run_id,operation_limit_per_campaign=10000,created_at=None):
    if not isinstance(run_id,str) or not run_id.strip(): raise ValueError("run_id required")
    _positive(operation_limit_per_campaign,"operation_limit_per_campaign")
    stamp=created_at or datetime.now(timezone.utc).isoformat(); dossiers=[]; done=[]; failed=[]
    for i,c in enumerate(CAMPAIGNS):
        try:
            p=run_campaign_probe(c,operation_limit=operation_limit_per_campaign); done.append(c)
            d=CampaignDossier(c,"COMPUTATIONAL_PROBE_COMPLETED",p,(f"Completed {p.operation_count} counted operations.","Exploratory output is UNVERIFIED."),(_NEXT[i],),"UNVERIFIED","NOT_SUBMITTED")
        except Exception as e:
            failed.append(c); fields=dict(campaign_id=c,probe_id="failed",parameters={"operation_limit":operation_limit_per_campaign},output={"error_type":type(e).__name__,"error":str(e)},operation_count=0,operation_limit=operation_limit_per_campaign,status="FAILED",limitations=("Failure requires researcher triage.",))
            p=ProbeResult(**fields,result_sha256=_sha(fields)); d=CampaignDossier(c,"EXECUTION_FAILED",p,("No positive finding recorded.",),("Inspect failure and rerun campaign.",),"MISSING","NOT_SUBMITTED")
        dossiers.append(d)
    payload=dict(run_id=run_id,created_at=stamp,campaign_dossiers=[asdict(x) for x in dossiers],campaign_count=6,completed_campaign_ids=done,failed_campaign_ids=failed,**INVARIANT)
    return ResearchCycleResults(run_id,stamp,tuple(dossiers),6,tuple(done),tuple(failed),_sha(payload),**INVARIANT)

def validate_research_cycle_results(r):
    if not isinstance(r,ResearchCycleResults) or tuple(x.campaign_id for x in r.campaign_dossiers)!=CAMPAIGNS or r.campaign_count!=6: raise ValueError("six-campaign coverage/order invalid")
    if set(r.completed_campaign_ids)&set(r.failed_campaign_ids) or set(r.completed_campaign_ids)|set(r.failed_campaign_ids)!=set(CAMPAIGNS): raise ValueError("campaign summary mismatch")
    if (r.proof_validity,r.theorem_resolution,r.claim_state_mutated)!=("NOT_VERIFIED","NOT_ASSESSED",False): raise ValueError("proof invariant violated")
    payload=dict(run_id=r.run_id,created_at=r.created_at,campaign_dossiers=[asdict(x) for x in r.campaign_dossiers],campaign_count=6,completed_campaign_ids=list(r.completed_campaign_ids),failed_campaign_ids=list(r.failed_campaign_ids),**INVARIANT)
    if _sha(payload)!=r.results_sha256: raise ValueError("cycle digest mismatch")
    for d in r.campaign_dossiers:
        f={k:v for k,v in asdict(d.probe).items() if k!="result_sha256"}
        if _sha(f)!=d.probe.result_sha256: raise ValueError("probe digest mismatch")
    return True
