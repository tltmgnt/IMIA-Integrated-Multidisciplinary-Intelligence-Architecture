"""Cross-campaign evidence synthesis; generated relationships are research proposals."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from typing import Any
from imia.campaign_evidence_registry import (
    CAMPAIGN_IDS, CampaignEvidenceRegistry, canonical_digest,
)

SCHEMA = "imia.cross-campaign-synthesis.v1"
OBSERVATION_FIELDS = {"pattern_id", "description", "value", "unit", "scope", "evidence_id"}

@dataclass(frozen=True)
class SynthesisResult:
    schema: str
    eligible_campaigns: tuple[str, ...]
    excluded_campaigns: tuple[tuple[str, str], ...]
    shared_patterns: tuple[dict[str, Any], ...]
    evidence_conflicts: tuple[dict[str, Any], ...]
    hypotheses: tuple[dict[str, Any], ...]
    limitations: tuple[str, ...]

def _normalise_observation(item: Any, allowed_evidence: set[str]) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(item, dict):
        return None, "observation must be an object"
    missing = OBSERVATION_FIELDS - set(item)
    if missing:
        return None, "missing observation fields: " + ", ".join(sorted(missing))
    for key in ("pattern_id", "description", "unit", "scope", "evidence_id"):
        if not isinstance(item[key], str) or not item[key].strip():
            return None, f"{key} must be a nonempty string"
    if item["evidence_id"] not in allowed_evidence:
        return None, "observation evidence_id is not linked to its campaign"
    try:
        value_digest = canonical_digest(item["value"])
    except (TypeError, ValueError):
        return None, "observation value must be canonical JSON"
    return {
        "pattern_id": item["pattern_id"].strip(),
        "description": item["description"].strip(),
        "value": item["value"],
        "value_digest": value_digest,
        "unit": item["unit"].strip(),
        "scope": item["scope"].strip(),
        "evidence_id": item["evidence_id"],
    }, None

class CrossCampaignEvidenceSynthesizer:
    """Compare explicitly structured observations from independently registered campaigns.

    Exact-key grouping is deliberately conservative. No embedding similarity,
    scientific truth inference, or theorem-state transition occurs here.
    """
    def __init__(self, registry: CampaignEvidenceRegistry):
        self.registry = registry

    def synthesize(self, min_campaigns: int = 2, reproduction_index: dict[str, Any] | None = None) -> SynthesisResult:
        if not isinstance(min_campaigns, int) or isinstance(min_campaigns, bool) or min_campaigns < 2:
            raise ValueError("min_campaigns must be an integer of at least 2")
        grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
        excluded: list[tuple[str, str]] = []
        eligible: list[str] = []
        for run_id, record in sorted(self.registry.campaigns.items()):
            validation = self.registry.validate_campaign(record)
            if not validation.valid:
                excluded.append((run_id, "campaign assurance failed: " + "; ".join(validation.errors)))
                continue
            if record.problem_id not in CAMPAIGN_IDS:
                excluded.append((run_id, "unknown campaign problem identifier"))
                continue
            observations = record.output.get("observations") if isinstance(record.output, dict) else None
            if not isinstance(observations, list):
                excluded.append((run_id, "output has no structured observations list"))
                continue
            valid_observations = []
            errors = []
            for raw in observations:
                item, error = _normalise_observation(raw, set(record.evidence_ids))
                if error:
                    errors.append(error)
                else:
                    valid_observations.append(item)
            if errors:
                excluded.append((run_id, "; ".join(sorted(set(errors)))))
                continue
            eligible.append(run_id)
            for item in valid_observations:
                key = (item["pattern_id"], item["unit"], item["scope"])
                grouped[key].append({
                    **item, "run_id": run_id, "problem_id": record.problem_id,
                    "claim_id": record.claim_id,
                })
        shared = []
        conflicts = []
        hypotheses = []
        for key in sorted(grouped):
            items = sorted(grouped[key], key=lambda x: (x["problem_id"], x["run_id"], x["evidence_id"]))
            by_campaign: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for item in items:
                by_campaign[item["problem_id"]].append(item)
            if len(by_campaign) < min_campaigns:
                continue
            values: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for item in items:
                values[item["value_digest"]].append(item)
            common = {
                "pattern_id": key[0], "unit": key[1], "scope": key[2],
                "campaigns": sorted(by_campaign),
                "campaign_count": len(by_campaign),
                "evidence_ids": sorted({item["evidence_id"] for item in items}),
                "run_ids": sorted({item["run_id"] for item in items}),
                "observation_count": len(items),
            }
            if reproduction_index is not None:
                from imia.reproduction_synthesis import assess_campaign_reproductions
                common["reproduction_assurance"] = assess_campaign_reproductions(common["run_ids"], reproduction_index)
            else:
                common["reproduction_assurance"] = {"state": "NOT_ASSESSED", "runs": [], "scientific_independence_established": False}
            if len(values) == 1:
                shared.append({**common, "classification": "REPEATED_OBSERVATION",
                               "value": items[0]["value"]})
                hypotheses.append({
                    "hypothesis_id": "H-SHARED-" + canonical_digest(common)[:16],
                    "kind": "CROSS_CAMPAIGN_STRUCTURE",
                    "statement": (
                        f"Investigate whether the repeated pattern '{key[0]}' "
                        f"reflects a shared structure across {len(by_campaign)} campaigns."
                    ),
                    "basis": common,
                    "status": "PROPOSED",
                    "required_tests": [
                        "Check domain-specific definitions and scope equivalence.",
                        "Reproduce each observation independently.",
                        "Construct a formal statement with explicit assumptions.",
                        "Attempt counterexamples and adversarial tests.",
                    ],
                    "theorem_verified": False,
                })
            else:
                conflict = {
                    **common,
                    "classification": "VALUE_DISAGREEMENT_REQUIRES_REVIEW",
                    "value_groups": [
                        {"value": group[0]["value"],
                         "campaigns": sorted({x["problem_id"] for x in group}),
                         "evidence_ids": sorted({x["evidence_id"] for x in group})}
                        for _, group in sorted(values.items())
                    ],
                    "interpretation": "Disagreement is not automatically a contradiction; check scope, definitions, methods, and uncertainty.",
                }
                conflicts.append(conflict)
                hypotheses.append({
                    "hypothesis_id": "H-CONFLICT-" + canonical_digest(common)[:16],
                    "kind": "CROSS_CAMPAIGN_DISCREPANCY",
                    "statement": (
                        f"Investigate why observations for '{key[0]}' differ "
                        "across campaigns under the declared unit and scope."
                    ),
                    "basis": conflict,
                    "status": "PROPOSED",
                    "required_tests": [
                        "Audit definitions, scope, units, and provenance.",
                        "Reproduce both observation groups independently.",
                        "Quantify uncertainty and test for measurement or modeling artifacts.",
                        "Request domain-expert adjudication before classifying a contradiction.",
                    ],
                    "theorem_verified": False,
                })
        return SynthesisResult(
            schema=SCHEMA, eligible_campaigns=tuple(sorted(set(eligible))),
            excluded_campaigns=tuple(sorted(excluded)),
            shared_patterns=tuple(shared), evidence_conflicts=tuple(conflicts),
            hypotheses=tuple(hypotheses),
            limitations=(
                "Only exact structured pattern_id, unit, and scope matches are grouped.",
                "Repeated observations and value disagreements are not mathematical discoveries.",
                "Evidence registration and digest checks do not authenticate external sources.",
                "This synthesizer does not infer theorem truth, proof validity, or causal relationships.",
                "Generated hypotheses remain PROPOSED until independent testing and formal review.",
            ),
        )
