"""Optional ResearchOS assurance adapter for bounded M50 observations.

Requires the separate tltmgnt/ResearchOs package. No external verification is
inferred from a probe or from same-runtime replay.
"""
from .six_campaign_cycle import digest


def assess_campaign(campaign):
    """Register a scoped observation with ResearchOS; never promote to proof."""
    from researchos import Claim, Evidence, EpistemicController, Status

    controller = EpistemicController()
    cid = campaign["problem_id"]
    probe = campaign["probe"]
    fingerprint = digest(probe)
    if fingerprint != campaign["probe_digest"]:
        raise ValueError("probe fingerprint mismatch")
    claim = Claim(identifier=cid, statement="Bounded observation: " + probe["scope"])
    controller.register(claim)
    controller.transition(cid, Status.UNVERIFIED)
    controller.add_evidence(cid, Evidence(
        identifier=cid + ":probe", source="imia:sha256:" + fingerprint,
        supports=bool(probe["check"]), independently_verified=False,
        origin_id="imia:same-runtime"))
    # A passing local check can support only the stated bounded observation.
    if probe["check"]:
        controller.transition(cid, Status.SUPPORTED)
    return {"problem_id": cid, "scope": probe["scope"],
            "status": claim.status.value, "probe_digest": fingerprint,
            "independent_reproduction": "NOT_RUN",
            "formal_proof": "NOT_RUN", "solution_claim": False,
            "assurance": "BLOCKED", "audit": controller.audit}
