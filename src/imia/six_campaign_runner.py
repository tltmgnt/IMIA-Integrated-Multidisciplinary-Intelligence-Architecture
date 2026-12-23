"""Execute six explicitly bounded computational proxy probes.

These probes exercise IMIA's finite integer workflow. They are not solvers,
discretizations, or proof attempts for the six Millennium Prize Problems.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

from imia.campaign_evidence_registry import CAMPAIGN_IDS
from imia.experiment import create_experiment_record, replay_experiment

SCHEMA = "imia.six-campaign-bounded-probe-cycle.v1"
PROFILES: dict[str, dict[str, Any]] = {
    "riemann-hypothesis": {
        "title": "Finite arithmetic proxy allocation",
        "probe_family": "finite_arithmetic_proxy",
        "variables": {"cutoff": {"min": 2, "max": 18}, "budget": {"min": 1, "max": 8}},
        "objective": {"sense": "max", "coefficients": {"cutoff": 1, "budget": 2}},
        "constraints": [{"name": "proxy_budget", "sense": "<=", "coefficients": {"cutoff": 1, "budget": 2}, "rhs": 24}],
    },
    "navier-stokes": {
        "title": "Finite discretized dynamics proxy allocation",
        "probe_family": "discretized_dynamics_proxy",
        "variables": {"resolution": {"min": 2, "max": 16}, "viscosity_level": {"min": 1, "max": 6}},
        "objective": {"sense": "max", "coefficients": {"resolution": 2, "viscosity_level": 1}},
        "constraints": [{"name": "compute_proxy", "sense": "<=", "coefficients": {"resolution": 2, "viscosity_level": 3}, "rhs": 35}],
    },
    "yang-mills-mass-gap": {
        "title": "Finite lattice energy proxy allocation",
        "probe_family": "finite_lattice_energy_proxy",
        "variables": {"sites": {"min": 2, "max": 12}, "coupling_level": {"min": 1, "max": 5}},
        "objective": {"sense": "max", "coefficients": {"sites": 1, "coupling_level": 3}},
        "constraints": [{"name": "lattice_budget", "sense": "<=", "coefficients": {"sites": 2, "coupling_level": 2}, "rhs": 28}],
    },
    "hodge-conjecture": {
        "title": "Rational linear algebra proxy allocation",
        "probe_family": "rational_linear_algebra_proxy",
        "variables": {"matrix_order": {"min": 1, "max": 10}, "rank_bound": {"min": 1, "max": 7}},
        "objective": {"sense": "max", "coefficients": {"matrix_order": 2, "rank_bound": 1}},
        "constraints": [{"name": "matrix_proxy_bound", "sense": "<=", "coefficients": {"matrix_order": 1, "rank_bound": 2}, "rhs": 20}],
    },
    "birch-swinnerton-dyer": {
        "title": "Finite prime arithmetic proxy allocation",
        "probe_family": "finite_prime_arithmetic_proxy",
        "variables": {"prime_bound": {"min": 2, "max": 20}, "sample_count": {"min": 1, "max": 8}},
        "objective": {"sense": "max", "coefficients": {"prime_bound": 1, "sample_count": 2}},
        "constraints": [{"name": "sampling_proxy_bound", "sense": "<=", "coefficients": {"prime_bound": 1, "sample_count": 2}, "rhs": 26}],
    },
    "p-vs-np": {
        "title": "Bounded Boolean encoding proxy allocation",
        "probe_family": "bounded_boolean_encoding_proxy",
        "variables": {"boolean_variables": {"min": 1, "max": 12}, "clauses": {"min": 1, "max": 10}},
        "objective": {"sense": "max", "coefficients": {"boolean_variables": 1, "clauses": 2}},
        "constraints": [{"name": "encoding_budget", "sense": "<=", "coefficients": {"boolean_variables": 2, "clauses": 1}, "rhs": 28}],
    },
}


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def build_probe_problem(problem_id: str) -> dict[str, Any]:
    """Return a deterministic toy optimization instance for one campaign label."""
    if problem_id not in PROFILES:
        raise ValueError(f"unsupported campaign id: {problem_id}")
    profile = PROFILES[problem_id]
    return {
        "problem_id": f"{problem_id}-bounded-proxy",
        "title": profile["title"],
        "variables": profile["variables"],
        "objective": profile["objective"],
        "constraints": profile["constraints"],
        "metadata": {
            "campaign_id": problem_id,
            "probe_family": profile["probe_family"],
            "scientific_scope": "toy finite integer proxy only",
        },
    }


def run_six_campaign_cycle(
    cycle_id: str,
    *,
    output_dir: str | Path | None = None,
    max_states: int = 10_000,
) -> dict[str, Any]:
    """Run and replay one finite proxy instance for each of the six campaign IDs."""
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id must be a non-empty string")
    if type(max_states) is not int or max_states < 1:
        raise ValueError("max_states must be a positive integer")

    dossiers = []
    for problem_id in CAMPAIGN_IDS:
        problem = build_probe_problem(problem_id)
        experiment = create_experiment_record(
            problem,
            max_states=max_states,
            software_version="0.1.0",
            environment={"runner": SCHEMA, "probe_scope": "bounded_integer_proxy"},
        )
        replay = replay_experiment(experiment)
        artifact = experiment["run_artifact"]
        dossiers.append({
            "campaign_id": problem_id,
            "cycle_id": cycle_id,
            "execution_status": "EXECUTED",
            "probe_family": PROFILES[problem_id]["probe_family"],
            "scope": "bounded integer toy proxy; not the mathematical problem",
            "problem_digest": experiment["problem_digest"],
            "experiment_digest": experiment["experiment_digest"],
            "run_id": artifact["run_id"],
            "candidate": artifact["candidate"],
            "verification": artifact["verification"],
            "replay": replay,
            "reproduction_status": "REPRODUCED" if replay["reproduced"] else "REPLAY_FAILED",
            "scientific_discovery_claim": False,
            "theorem_verified": False,
            "run_artifact": artifact,
        })

    all_reproduced = all(item["replay"]["valid"] and item["replay"]["reproduced"] for item in dossiers)
    cycle = {
        "schema": SCHEMA,
        "cycle_id": cycle_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "engine": "imia.experiment.create_experiment_record + replay_experiment",
        "execution_scope": "six bounded integer toy proxies",
        "campaigns_expected": len(CAMPAIGN_IDS),
        "campaigns_executed": len(dossiers),
        "campaigns_reproduced": sum(item["reproduction_status"] == "REPRODUCED" for item in dossiers),
        "status": "EXECUTED_AND_REPLAYED" if all_reproduced else "EXECUTED_WITH_REPLAY_FAILURES",
        "dossiers": dossiers,
        "cross_campaign_analysis": {
            "status": "NOT_PERFORMED",
            "reason": "Toy proxy outputs are not scientific observations about the six target problems.",
            "shared_execution_engine": True,
            "shared_probe_form": "bounded integer optimization",
        },
        "scientific_discovery_claim": False,
        "solution_claim": False,
        "theorem_verified": False,
        "limitations": [
            "These are small synthetic optimization instances selected to exercise the execution and replay pipeline.",
            "They do not implement the Riemann zeta function, Navier-Stokes equations, Yang-Mills theory, Hodge theory, BSD arithmetic, or general SAT complexity analysis.",
            "PASS verifies only the encoded finite optimization instance and deterministic replay.",
            "No Millennium Problem solution, conjecture proof, or scientific discovery is claimed.",
        ],
    }
    cycle["cycle_digest"] = _digest(cycle)

    if output_dir is not None:
        destination = Path(output_dir)
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / f"{cycle_id}.json"
        path.write_text(json.dumps(cycle, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        cycle["artifact_path"] = str(path)
    return cycle
