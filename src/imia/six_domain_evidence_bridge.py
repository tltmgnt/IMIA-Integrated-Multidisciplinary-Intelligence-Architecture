"""Evidence bridge for bounded six-domain probe cycles.

Primary outputs are registered as PROPOSED claims with immutable evidence
references. A campaign execution record is only registered after a caller
supplies a separately identified reproduction artifact. Identity metadata is
declarative and is not authenticated by this module.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from imia.campaign_evidence_registry import (
    CAMPAIGN_IDS,
    CampaignEvidenceRegistry,
    CampaignExecutionRecord,
    ReproductionArtifact,
    canonical_digest,
)
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim

CYCLE_SCHEMA = "imia.six-domain-probe-cycle.v1"
BRIDGE_SCHEMA = "imia.six-domain-evidence-registration.v1"


def _validate_cycle(cycle: dict[str, Any]) -> None:
    if not isinstance(cycle, dict) or cycle.get("schema") != CYCLE_SCHEMA:
        raise ValueError("unsupported six-domain probe cycle schema")
    cycle_id = cycle.get("cycle_id")
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("cycle_id is required")
    digest = cycle.get("cycle_digest")
    payload = {key: value for key, value in cycle.items() if key != "cycle_digest"}
    if not isinstance(digest, str) or canonical_digest(payload) != digest:
        raise ValueError("cycle digest mismatch")
    dossiers = cycle.get("dossiers")
    if not isinstance(dossiers, list) or len(dossiers) != len(CAMPAIGN_IDS):
        raise ValueError("cycle must contain exactly six dossiers")
    by_id = {item.get("campaign_id"): item for item in dossiers if isinstance(item, dict)}
    if set(by_id) != set(CAMPAIGN_IDS):
        raise ValueError("cycle must contain exactly one dossier for each registered campaign")
    for problem_id, dossier in by_id.items():
        if dossier.get("status") != "EXECUTED":
            raise ValueError(f"{problem_id}: probe execution is not marked EXECUTED")
        if dossier.get("scientific_discovery_claim") is not False:
            raise ValueError(f"{problem_id}: scientific discovery claims must remain false")
        if dossier.get("solution_claim") is not False or dossier.get("theorem_verified") is not False:
            raise ValueError(f"{problem_id}: solution and theorem claims must remain false")
        if not isinstance(dossier.get("configuration"), dict) or not dossier["configuration"]:
            raise ValueError(f"{problem_id}: effective configuration is missing")
        if not isinstance(dossier.get("result"), dict) or not dossier["result"]:
            raise ValueError(f"{problem_id}: result payload is missing")
        if not isinstance(dossier.get("implementation_id"), str) or not dossier["implementation_id"].strip():
            raise ValueError(f"{problem_id}: implementation identity is missing")


def register_probe_cycle_evidence(
    cycle: dict[str, Any],
    registry: CampaignEvidenceRegistry,
    *,
    implementation_id: str,
    operator_id: str,
    environment_id: str,
) -> dict[str, Any]:
    """Register primary outputs and PROPOSED claims; do not imply reproduction."""
    _validate_cycle(cycle)
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be a CampaignEvidenceRegistry")
    for name, value in (("implementation_id", implementation_id),
                        ("operator_id", operator_id), ("environment_id", environment_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty")
    cycle_id = cycle["cycle_id"]
    collected_at = cycle["created_at"]
    try:
        datetime.fromisoformat(collected_at.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError("cycle created_at must be an ISO-8601 timestamp") from None

    dossiers = {item["campaign_id"]: item for item in cycle["dossiers"]}
    planned = []
    for problem_id in CAMPAIGN_IDS:
        dossier = dossiers[problem_id]
        evidence_id = f"probe-output:{cycle_id}:{problem_id}"
        claim_id = f"probe-claim:{cycle_id}:{problem_id}"
        run_id = f"probe-run:{cycle_id}:{problem_id}"
        if evidence_id in registry.evidence:
            raise ValueError(f"evidence already registered: {evidence_id}")
        if any(item.id == claim_id for item in registry.proof_registry.claims):
            raise ValueError(f"claim already registered: {claim_id}")
        output_digest = canonical_digest(dossier["result"])
        evidence = EvidenceRecord(
            evidence_id=evidence_id,
            source_id=implementation_id,
            locator=f"imia://cycles/{cycle_id}/{problem_id}",
            evidence_type="bounded-computational-probe-output",
            collected_at=collected_at,
            method=dossier["implementation_id"],
            description="Recorded bounded computational output; not a theorem proof or scientific discovery.",
            source_version=implementation_id,
            transformations=[],
            reviewer="",
            metadata={
                "cycle_id": cycle_id,
                "problem_id": problem_id,
                "run_id": run_id,
                "operator_id": operator_id,
                "environment_id": environment_id,
                "engine_implementation": dossier["implementation_id"],
                "configuration": dossier["configuration"],
                "output": dossier["result"],
                "output_digest": output_digest,
                "cycle_digest": cycle["cycle_digest"],
                "scientific_discovery_claim": False,
                "solution_claim": False,
                "theorem_verified": False,
            },
        )
        planned.append((problem_id, claim_id, evidence))
    # All identifiers and payloads are prevalidated before the first mutation.
    for problem_id, claim_id, evidence in planned:
        registry.register_evidence(evidence)
        registry.proof_registry.claims.append(Claim(
            id=claim_id,
            statement=f"Bounded computational probe output recorded for {problem_id} in cycle {cycle_id}.",
            status="PROPOSED",
            evidence_ids=(evidence.evidence_id,),
            provenance=(implementation_id, cycle["cycle_digest"]),
        ))
    return {
        "schema": BRIDGE_SCHEMA,
        "cycle_id": cycle_id,
        "cycle_digest": cycle["cycle_digest"],
        "status": "EVIDENCE_REGISTERED_REPRODUCTION_PENDING",
        "campaigns_registered": len(planned),
        "campaigns_reproduced": 0,
        "dossiers": [
            {"problem_id": problem_id, "claim_id": claim_id,
             "evidence_id": evidence.evidence_id,
             "output_digest": evidence.metadata["output_digest"],
             "claim_status": "PROPOSED",
             "reproduction_status": "PENDING"}
            for problem_id, claim_id, evidence in planned
        ],
        "solution_claim": False,
        "theorem_verified": False,
        "limitations": [
            "Implementation, operator, and environment identifiers are caller-declared, not authenticated.",
            "A digest detects later payload changes but does not establish correctness or source authenticity.",
            "No independent reproduction, formal proof, adversarial review, or expert review is implied.",
        ],
    }


def register_independent_reproduction(
    cycle: dict[str, Any],
    registry: CampaignEvidenceRegistry,
    *,
    problem_id: str,
    reproduction_payload: Any,
    reproduction_id: str,
    reproduction_implementation_id: str,
    reproduction_operator_id: str,
    reproduction_environment_id: str,
    reproduced_at: str,
    primary_implementation_id: str,
    primary_operator_id: str,
    primary_environment_id: str,
) -> dict[str, Any]:
    """Register a caller-supplied independent output only when it exactly matches."""
    _validate_cycle(cycle)
    if problem_id not in CAMPAIGN_IDS:
        raise ValueError(f"unsupported campaign id: {problem_id}")
    required = {
        "reproduction_id": reproduction_id,
        "reproduction_implementation_id": reproduction_implementation_id,
        "reproduction_operator_id": reproduction_operator_id,
        "reproduction_environment_id": reproduction_environment_id,
        "reproduced_at": reproduced_at,
        "primary_implementation_id": primary_implementation_id,
        "primary_operator_id": primary_operator_id,
        "primary_environment_id": primary_environment_id,
    }
    for name, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty")
    try:
        datetime.fromisoformat(reproduced_at.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("reproduced_at must be an ISO-8601 timestamp") from None
    if reproduction_implementation_id == primary_implementation_id:
        raise ValueError("independent reproduction must use a different implementation identity")
    if reproduction_operator_id == primary_operator_id:
        raise ValueError("independent reproduction must use a different operator identity")
    if reproduction_environment_id == primary_environment_id:
        raise ValueError("independent reproduction must use a different environment identity")

    dossier = next(item for item in cycle["dossiers"] if item["campaign_id"] == problem_id)
    if primary_implementation_id != dossier["implementation_id"]:
        raise ValueError("primary implementation identity does not match cycle dossier")
    primary_output = dossier["result"]
    primary_digest = canonical_digest(primary_output)
    reproduction_digest = canonical_digest(reproduction_payload)
    if reproduction_digest != primary_digest or reproduction_payload != primary_output:
        raise ValueError("independent reproduction output does not match primary output")
    evidence_id = f"probe-output:{cycle['cycle_id']}:{problem_id}"
    if not isinstance(registry, CampaignEvidenceRegistry):
        raise TypeError("registry must be a CampaignEvidenceRegistry")
    evidence = registry.resolve_evidence(evidence_id)
    metadata = evidence.metadata
    if metadata.get("cycle_digest") != cycle["cycle_digest"]:
        raise ValueError("registered evidence belongs to a different cycle digest")
    if metadata.get("implementation_id") != primary_implementation_id:
        raise ValueError("primary implementation identity does not match registered evidence")
    if metadata.get("operator_id") != primary_operator_id:
        raise ValueError("primary operator identity does not match registered evidence")
    if metadata.get("environment_id") != primary_environment_id:
        raise ValueError("primary environment identity does not match registered evidence")
    claim_id = f"probe-claim:{cycle['cycle_id']}:{problem_id}"
    record = CampaignExecutionRecord(
        run_id=f"probe-run:{cycle['cycle_id']}:{problem_id}",
        problem_id=problem_id,
        claim_id=claim_id,
        started_at=cycle["created_at"],
        completed_at=cycle["created_at"],
        method="bounded-domain-specific-computational-probe",
        implementation_id=primary_implementation_id,
        operator_id=primary_operator_id,
        environment_id=primary_environment_id,
        configuration=dossier["configuration"],
        output=primary_output,
        output_digest=primary_digest,
        evidence_ids=(evidence_id,),
        reproduction=ReproductionArtifact(
            reproduction_id=reproduction_id,
            implementation_id=reproduction_implementation_id,
            operator_id=reproduction_operator_id,
            environment_id=reproduction_environment_id,
            executed_at=reproduced_at,
            payload=reproduction_payload,
            payload_digest=reproduction_digest,
            method="caller-supplied independent implementation output",
        ),
        metadata={
            "cycle_id": cycle["cycle_id"],
            "cycle_digest": cycle["cycle_digest"],
            "assurance_scope": "bounded computational output only",
            "scientific_discovery_claim": False,
            "solution_claim": False,
            "theorem_verified": False,
        },
    )
    validation = registry.register_campaign(record)
    return {
        "problem_id": problem_id,
        "run_id": record.run_id,
        "status": "REPRODUCTION_MATCH_RECORDED",
        "registry_validation": {
            "valid": validation.valid,
            "output_digest_verified": validation.output_digest_verified,
            "reproduction_digest_verified": validation.reproduction_digest_verified,
            "reproduction_output_matches": validation.reproduction_output_matches,
            "errors": list(validation.errors),
        },
        "claim_status": "PROPOSED",
        "scientific_discovery_claim": False,
        "solution_claim": False,
        "theorem_verified": False,
        "limitations": [
            "The registry validates declared identity separation and output equality, not real-world independence.",
            "A matching bounded computation does not establish a mathematical theorem or Millennium Problem solution.",
        ],
    }
