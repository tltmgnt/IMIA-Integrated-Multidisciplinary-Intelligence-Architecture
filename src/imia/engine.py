"""End-to-end pipeline orchestration."""
from .gap import analyze_gap
from .hypothesis import generate_hypotheses

def run_analysis(observed, target):
    errors = observed.validate() + target.validate()
    if errors:
        raise ValueError("invalid system: " + "; ".join(errors))
    gap = analyze_gap(observed, target)
    return {
        "engine": "IMIA-OMEGA-REFERENCE", "engine_version": "0.1.0",
        "observed_system": observed.system_id, "target_system": target.system_id,
        "domain": observed.domain,
        "observed_digest": observed.content_digest(),
        "target_digest": target.content_digest(),
        "gap_analysis": gap, "hypotheses": generate_hypotheses(gap),
        "verification_note": "Hypotheses are proposals; acceptance requires independent evidence and review.",
    }
