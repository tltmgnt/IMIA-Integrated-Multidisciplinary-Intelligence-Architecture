"""Bounded six-track research cycle. Probes are not Millennium problem proofs."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import uuid
from datetime import datetime, timezone
from pathlib import Path

from imia.millennium import list_problems
from imia.millennium_workspace import new_workspace, dashboard
from imia.experiment import create_experiment_record, replay_experiment
from imia.domain_campaign_models import run_domain_campaign

SCHEMA = "imia.six-campaign-cycle/1"
IDS = ("riemann-hypothesis", "navier-stokes", "yang-mills-mass-gap",
       "hodge-conjecture", "birch-swinnerton-dyer", "p-vs-np")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def probe(problem_id):
    """Return a finite, explicitly scoped computational observation."""
    if problem_id == "riemann-hypothesis":
        from fractions import Fraction
        value = sum((Fraction(1, n*n) for n in range(1, 101)), Fraction())
        return {"scope": "finite reciprocal-square sum, not zeta zeros",
                "output": [value.numerator, value.denominator],
                "check": 1 < value < 2}
    if problem_id == "navier-stokes":
        # Periodic discrete diffusion, not the 3D Navier–Stokes equations.
        u = [0, 1, 0, -1]
        for _ in range(10):
            u = [u[i] + (u[(i-1) % 4] - 2*u[i] + u[(i+1) % 4]) / 4
                 for i in range(4)]
        return {"scope": "one-dimensional discrete diffusion",
                "output": u, "check": sum(u) == 0}
    if problem_id == "yang-mills-mass-gap":
        # A finite abelian plaquette is not nonabelian continuum Yang–Mills.
        links = [1, 1j, -1, 1j]  # oriented links: product is the identity
        product = 1+0j
        for link in links:
            product *= link
        return {"scope": "finite U(1) plaquette",
                "output": [product.real, product.imag], "check": product == 1}
    if problem_id == "hodge-conjecture":
        # Boundary of an oriented triangle; boundary of boundary is zero.
        edges = [(0, 1), (1, 2), (2, 0)]
        boundary = [0, 0, 0]
        for a, b in edges:
            boundary[a] -= 1
            boundary[b] += 1
        return {"scope": "simplicial triangle, not algebraic cycles",
                "output": boundary, "check": boundary == [0, 0, 0]}
    if problem_id == "birch-swinnerton-dyer":
        p = 7
        points = 1 + sum((y*y-x*x*x+x) % p == 0
                         for x in range(p) for y in range(p))
        trace = p + 1 - points
        return {"scope": "point count on y^2=x^3-x over F_7",
                "output": {"points": points, "trace": trace},
                "check": trace*trace <= 4*p}
    if problem_id == "p-vs-np":
        from itertools import product
        assignments = [list(a) for a in product((0, 1), repeat=3)
                       if (a[0] or a[1]) and (not a[1] or a[2])]
        return {"scope": "three-variable finite SAT enumeration",
                "output": assignments, "check": len(assignments) == 4}
    raise ValueError("unknown campaign")


def run_cycle():
    """Run six smoke probes plus six bounded domain-faithful model families."""
    problems = {p.id: p for p in list_problems()}
    if set(IDS) - problems.keys():
        raise ValueError("six-track registry incomplete")
    run_id = uuid.uuid4().hex
    campaigns = []
    for pid in IDS:
        workspace = new_workspace(pid)
        result = probe(pid)
        replay = probe(pid)
        domain_model = run_domain_campaign(pid)
        campaigns.append({
            "problem_id": pid, "title": problems[pid].title,
            "workspace": dashboard(workspace), "probe": result,
            "probe_experiment_class": "SMOKE_TEST_ONLY",
            "domain_model": domain_model,
            "domain_model_digest": digest(domain_model),
            "domain_model_execution_status": domain_model["execution_status"],
            "same_runtime_replay": result == replay,
            "probe_digest": digest(result),
            "independent_reproduction": "NOT_RUN",
            "formal_proof": "NOT_RUN", "solution_claim": False,
            "assurance": "BLOCKED",
        })
    # Exercise the existing bounded integer workflow separately; it is not
    # a proof or a substitute for the domain-specific probes above.
    model = {"problem_id": "cycle-check", "title": "Bounded workflow check",
             "variables": {"x": {"min": 0, "max": 2}},
             "objective": {"sense": "max", "coefficients": {"x": 1}},
             "constraints": []}
    record = create_experiment_record(model, max_states=100)
    replay = replay_experiment(record)
    report = {"schema": SCHEMA, "run_id": run_id,
              "created_at": datetime.now(timezone.utc).isoformat(),
              "environment": {"python": platform.python_version()},
              "campaigns": campaigns,
              "counts": {\n                  "campaigns": len(campaigns),
                  "smoke_tests": len(campaigns),
                  "domain_faithful_bounded_experiments": sum(c["domain_model_execution_status"] == "PASS" for c in campaigns),
                  "independent_reproductions": 0, "formal_verifications": 0,
                  "expert_reviews": 0, "accepted_dossiers": 0,
              },
              "workflow_record": record,
              "workflow_replay": replay,
              "cross_problem": [{"id": "H-OPS-001",
                 "hypothesis": "Shared evidence envelopes may support all tracks",
                 "status": "PROPOSED",
                 "test": "Round-trip records and reject altered evidence",
                 "limitation": "Engineering hypothesis, not a mathematical reduction"}],
              "solution_claim": False, "assurance": "BLOCKED",
              "limitations": ["Domain-faithful bounded models and separate smoke probes only; no proof or refutation.",
                 "Same-runtime replay is not independent reproduction.",
                 "No formal proof or human mathematical review performed."]}
    report["digest"] = digest(report)
    return report


def write_cycle(report, directory):
    """Write JSON and per-campaign dossiers without overwriting existing runs."""
    root = Path(directory) / report["run_id"]
    root.mkdir(parents=True, exist_ok=False)
    def write(name, data):
        (root / name).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
    write("results.json", report)
    for campaign in report["campaigns"]:
        write(campaign["problem_id"] + ".json", campaign)
    write("cross-problem.json", report["cross_problem"])
    write("manifest.json", {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(root.glob("*.json"))})
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="research/cycles")
    parser.add_argument("--researchos", action="store_true",
                        help="assess bounded observations with installed ResearchOS")
    args = parser.parse_args()
    report = run_cycle()
    if args.researchos:
        from .researchos_assurance import assess_campaign
        report["researchos_assessments"] = [assess_campaign(c) for c in report["campaigns"]]
        report.pop("digest")
        report["digest"] = digest(report)
    root = write_cycle(report, args.out)
    print(json.dumps({"run_id": report["run_id"], "directory": str(root),
                      "assurance": report["assurance"],
                      "solution_claim": False}, indent=2))


if __name__ == "__main__":
    main()
