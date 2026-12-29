"""Repository-native evidence and dependency assurance for research campaigns."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
import re
from typing import Any
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, ProofRegistry

SCHEMA = "imia.campaign-evidence-registry.v1"
CAMPAIGN_IDS = ("riemann-hypothesis", "navier-stokes", "yang-mills-mass-gap",
                "hodge-conjecture", "birch-swinnerton-dyer", "p-vs-np")

def canonical_digest(value: Any) -> str:
    """Hash canonical JSON; integrity metadata is not authentication."""
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()

def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

@dataclass(frozen=True)
class ReproductionArtifact:
    reproduction_id: str
    implementation_id: str
    operator_id: str
    environment_id: str
    executed_at: str
    payload: Any
    payload_digest: str
    method: str
    input_digest: str | None = None

@dataclass(frozen=True)
class CampaignExecutionRecord:
    run_id: str
    problem_id: str
    claim_id: str
    started_at: str
    completed_at: str
    method: str
    implementation_id: str
    operator_id: str
    environment_id: str
    configuration: dict[str, Any]
    output: Any
    output_digest: str
    evidence_ids: tuple[str, ...]
    reproduction: ReproductionArtifact
    proof_artifact_ids: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class CampaignValidation:
    run_id: str
    valid: bool
    errors: tuple[str, ...]
    resolved_evidence: tuple[tuple[str, str], ...]
    output_digest_verified: bool
    reproduction_digest_verified: bool
    reproduction_output_matches: bool

class CampaignEvidenceRegistry:
    """In-memory append-only registry; persist deterministic snapshots externally."""
    def __init__(self, proof_registry: ProofRegistry | None = None):
        self.evidence: dict[str, EvidenceRecord] = {}
        self.campaigns: dict[str, CampaignExecutionRecord] = {}
        self.proof_registry = proof_registry or ProofRegistry()

    def register_evidence(self, record: EvidenceRecord) -> str:
        if not isinstance(record, EvidenceRecord):
            raise TypeError("evidence must be an EvidenceRecord")
        errors = record.validate()
        if errors:
            raise ValueError("invalid evidence record: " + "; ".join(errors))
        if record.evidence_id in self.evidence:
            raise ValueError(f"evidence already registered: {record.evidence_id}")
        self.evidence[record.evidence_id] = deepcopy(record)
        return record.digest()

    def resolve_evidence(self, evidence_id: str) -> EvidenceRecord:
        try:
            return deepcopy(self.evidence[evidence_id])
        except KeyError as exc:
            raise KeyError(f"unresolved evidence reference: {evidence_id}") from exc

    def register_campaign(self, record: CampaignExecutionRecord) -> CampaignValidation:
        if not isinstance(record, CampaignExecutionRecord):
            raise TypeError("campaign must be a CampaignExecutionRecord")
        if record.run_id in self.campaigns:
            raise ValueError(f"campaign run already registered: {record.run_id}")
        result = self.validate_campaign(record)
        if not result.valid:
            raise ValueError("campaign record rejected: " + "; ".join(result.errors))
        self.campaigns[record.run_id] = deepcopy(record)
        return result

    def validate_campaign(self, record: CampaignExecutionRecord) -> CampaignValidation:
        errors: list[str] = []
        if record.problem_id not in CAMPAIGN_IDS:
            errors.append("unknown six-campaign problem_id")
        for name in ("run_id", "claim_id", "started_at", "completed_at", "method",
                     "implementation_id", "operator_id", "environment_id"):
            if not _text(getattr(record, name)):
                errors.append(f"{name} is required")
        if not isinstance(record.configuration, dict) or not record.configuration:
            errors.append("nonempty execution configuration is required")
        claims = {item.id: item for item in self.proof_registry.claims}
        claim = claims.get(record.claim_id)
        if claim is None:
            errors.append(f"claim is not registered: {record.claim_id}")
        output_ok = False
        try:
            output_ok = canonical_digest(record.output) == record.output_digest
        except (TypeError, ValueError):
            errors.append("execution output is not canonical JSON data")
        if not output_ok:
            errors.append("execution output digest mismatch")
        resolved = []
        for evidence_id in record.evidence_ids:
            evidence = self.evidence.get(evidence_id)
            if evidence is None:
                errors.append(f"unresolved evidence reference: {evidence_id}")
            else:
                for issue in evidence.validate():
                    errors.append(f"evidence {evidence_id}: {issue}")
                resolved.append((evidence_id, evidence.digest()))
        if claim is not None:
            missing = set(record.evidence_ids) - set(claim.evidence_ids)
            if missing:
                errors.append("campaign evidence not linked to claim: " + ", ".join(sorted(missing)))
        for proof_id in record.proof_artifact_ids:
            if not any(item.id == proof_id and item.claim_id == record.claim_id
                       for item in self.proof_registry.formal_checks):
                errors.append(f"unresolved formal proof artifact: {proof_id}")
        rep = record.reproduction
        rep_digest_ok = rep_output_ok = False
        if not isinstance(rep, ReproductionArtifact):
            errors.append("reproduction artifact is missing or invalid")
        else:
            for name in ("reproduction_id", "implementation_id", "operator_id",
                         "environment_id", "executed_at", "method"):
                if not _text(getattr(rep, name)):
                    errors.append(f"reproduction {name} is required")
            if rep.input_digest is not None and (
                not isinstance(rep.input_digest, str)
                or not re.fullmatch(r"[0-9a-f]{64}", rep.input_digest)
            ):
                errors.append("reproduction input digest must be lowercase SHA-256")
            campaign_input_digest = record.configuration.get("input_digest")
            if (
                rep.input_digest is not None
                and campaign_input_digest is not None
                and rep.input_digest != campaign_input_digest
            ):
                errors.append("reproduction input digest mismatch with campaign input digest")
            try:
                rep_digest_ok = canonical_digest(rep.payload) == rep.payload_digest
            except (TypeError, ValueError):
                errors.append("reproduction payload is not canonical JSON data")
            if not rep_digest_ok:
                errors.append("reproduction payload digest mismatch")
            rep_output_ok = rep.payload_digest == record.output_digest and rep.payload == record.output
            if not rep_output_ok:
                errors.append("reproduction payload does not match retained execution output")
            if rep.implementation_id == record.implementation_id:
                errors.append("reproduction implementation must differ from primary implementation")
            if rep.operator_id == record.operator_id:
                errors.append("reproduction operator must differ from primary operator")
            if rep.environment_id == record.environment_id:
                errors.append("reproduction environment must differ from primary environment")
        return CampaignValidation(record.run_id, not errors, tuple(errors), tuple(resolved),
                                  output_ok, rep_digest_ok, rep_output_ok)

    def revalidate_changed_evidence(self, evidence_id: str) -> dict[str, Any]:
        """Return a read-only impact report and proposed registry with affected claims reopened."""
        if evidence_id not in self.evidence:
            raise KeyError(f"unknown evidence: {evidence_id}")
        roots = sorted({r.claim_id for r in self.campaigns.values()
                        if evidence_id in r.evidence_ids})
        claim_map = {c.id: c for c in self.proof_registry.claims}
        if any(root not in claim_map for root in roots):
            raise ValueError("campaign references an unknown proof claim")
        affected = set(roots)
        for root in roots:
            affected.update(self.proof_registry.downstream_impact(root))
        reopen = {key for key in affected if key in claim_map
                  and claim_map[key].status in {"SUPPORTED", "REPRODUCED"}}
        revised = ProofRegistry(
            claims=[Claim(c.id, c.statement, "UNDER_REVIEW" if c.id in reopen else c.status,
                          c.evidence_ids, c.provenance) for c in self.proof_registry.claims],
            assumptions=list(self.proof_registry.assumptions),
            dependencies=list(self.proof_registry.dependencies),
            formal_checks=list(self.proof_registry.formal_checks),
            traceability_reviews=list(self.proof_registry.traceability_reviews))
        return {
            "changed_evidence_id": evidence_id,
            "campaign_runs": sorted(r.run_id for r in self.campaigns.values()
                                    if evidence_id in r.evidence_ids),
            "root_claims": roots, "affected_claims": sorted(affected),
            "claims_reopened": sorted(reopen), "proposed_status": "UNDER_REVIEW",
            "claim_falsity_inferred": False, "mutated": False,
            "revised_proof_registry": revised,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "evidence": [asdict(self.evidence[k]) for k in sorted(self.evidence)],
            "campaigns": [asdict(self.campaigns[k]) for k in sorted(self.campaigns)],
            "proof_registry": self.proof_registry.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CampaignEvidenceRegistry":
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            raise ValueError("unsupported campaign evidence registry schema")
        from imia.proof_registry import ProofRegistry
        result = cls(ProofRegistry.from_dict(data["proof_registry"]))
        for raw in data.get("evidence", []):
            result.register_evidence(EvidenceRecord(**raw))
        for raw in data.get("campaigns", []):
            raw = dict(raw)
            rep = ReproductionArtifact(**raw.pop("reproduction"))
            raw["evidence_ids"] = tuple(raw.get("evidence_ids", ()))
            raw["proof_artifact_ids"] = tuple(raw.get("proof_artifact_ids", ()))
            result.register_campaign(CampaignExecutionRecord(**raw, reproduction=rep))
        return result
