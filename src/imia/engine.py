"""End-to-end pipeline orchestration."""
from .gap import analyze_gap
from .hypothesis import generate_hypotheses
from .tic import analyze_topological_gaps, build_gap_resolution_plan


def run_analysis(observed, target):
    errors = observed.validate() + target.validate()
    if errors:
        raise ValueError("invalid system: " + "; ".join(errors))
    gap = analyze_gap(observed, target)
    tic = analyze_topological_gaps(observed, target)
    return {
        "engine": "IMIA-OMEGA-REFERENCE", "engine_version": "0.1.0",
        "observed_system": observed.system_id, "target_system": target.system_id,
        "domain": observed.domain,
        "observed_digest": observed.content_digest(),
        "target_digest": target.content_digest(),
        "gap_analysis": gap,
        "topological_intelligence": tic,
        "gap_resolution_plan": build_gap_resolution_plan(tic),
        "hypotheses": generate_hypotheses(gap),
        "verification_note": (
            "Hypotheses are proposals; acceptance requires independent evidence and review. "
            "TIC scores are provisional target-relative priorities, not scientific truth."
        ),
    }
