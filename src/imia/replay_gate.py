"""Graph-wide replay gate; trust policy and reviewed bindings are caller supplied."""
from dataclasses import dataclass
from .integrity_gate import assess_integrity_gate
from .lean_replay import assess_replay


@dataclass(frozen=True)
class ReplayGate:
    integrity: object
    replays: tuple
    review_ready: bool
    proof_validity: str = "NOT_ASSESSED"


def assess_replay_gate(items, root, reviews, statements, bundles,
        trusted_assumptions, correspondences, execution_bindings, evidence,
        *, policy, producer_environment, authenticate, runs, theorem_names,
        allowed_axioms, reviewed_bindings, executable, timeout_seconds=30):
    """Require a successful replay for each reachable integrity assessment.

    Bindings must be independently reviewed and the executable/environment
    trusted by the caller. Replay is not a sandbox or proof of truth.
    """
    gate = assess_integrity_gate(items, root, reviews, statements, bundles,
        trusted_assumptions, correspondences, execution_bindings, evidence,
        policy=policy, producer_environment=producer_environment,
        authenticate=authenticate, runs=runs, theorem_names=theorem_names,
        allowed_axioms=allowed_axioms)
    results = []
    for oid, audit in gate.audits:
        bundle, run = bundles.get(oid), runs.get(oid)
        name, binding = theorem_names.get(oid), reviewed_bindings.get(oid)
        if (bundle is None or run is None or name is None or binding is None
                or audit is None or not audit.accepted):
            results.append((oid, None))
            continue
        replay = assess_replay(run, theorem=bundle.theorem,
            candidate=bundle.candidate, result=bundle.result,
            theorem_name=name, reviewed_binding=binding,
            allowed_axioms=allowed_axioms, executable=executable,
            timeout_seconds=timeout_seconds)
        results.append((oid, replay))
    ready = gate.review_ready and bool(results) and all(
        r is not None and r.accepted for _, r in results)
    return ReplayGate(gate, tuple(results), ready)
