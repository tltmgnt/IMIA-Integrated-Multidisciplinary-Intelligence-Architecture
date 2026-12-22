"""Artifact-backed remediation evidence validation (IMIA Milestone 203).

Recomputes artifact digests from supplied bytes, requires evidence to already
exist in the Milestone 202 append-only registry, and delegates signature and
organization-independence decisions to Milestone 201's trusted verifier.
No untrusted Lean execution occurs here.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Callable, Iterable, Mapping

from .dual_pathway_block_unblock_201 import (
    BlockAssessment, RemediationEvidence, UnblockAssessment,
)
from .persistent_blocker_registry_202 import PersistentBlockerRegistry

PROOF_VALIDITY = "NOT_VERIFIED"
THEOREM_RESOLUTION = "NOT_ASSESSED"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_artifact_id(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("artifact ID is required")
    if value in {".", ".."} or "/" in value or "\\" in value or "\x00" in value:
        raise ValueError("artifact ID must be a safe opaque identifier")


@dataclass(frozen=True)
class ArtifactValidation:
    evidence_id: str
    supplied: bool
    nonempty: bool
    expected_sha256: str
    computed_sha256: str
    digest_matches: bool
    registry_recorded: bool
    blockers: tuple[str, ...]

    @property
    def accepted_for_assessment(self):
        return self.supplied and self.nonempty and self.digest_matches and self.registry_recorded and not self.blockers


@dataclass(frozen=True)
class RemediationValidationReport:
    problem_id: str
    gate_ids: tuple[str, ...]
    artifact_validations: tuple[ArtifactValidation, ...]
    accepted_evidence_ids: tuple[str, ...]
    rejected_evidence_ids: tuple[str, ...]
    upstream_assessment: UnblockAssessment
    decision: str
    report_sha256: str
    proof_validity: str = PROOF_VALIDITY
    theorem_resolution: str = THEOREM_RESOLUTION
    claim_state_mutated: bool = False


def _registry_evidence(registry: PersistentBlockerRegistry):
    recorded = {}
    for event in registry.events:
        if event.event_type == "EVIDENCE_RECORDED":
            raw = event.payload.get("evidence")
            if isinstance(raw, dict):
                recorded[raw.get("evidence_id")] = raw
    return recorded


def validate_remediation_artifacts(
    assessment: BlockAssessment,
    evidence: Iterable[RemediationEvidence],
    artifact_bytes_by_evidence_id: Mapping[str, bytes],
    registry: PersistentBlockerRegistry,
    *,
    trusted_signature_verifier: Callable[[str, bytes, str], bool] | None = None,
    required_independent_organizations: int = 2,
) -> RemediationValidationReport:
    """Validate bytes and registry provenance before invoking the trusted gate.

    The artifact map is keyed by evidence_id. Each value must be the exact
    bytes whose SHA-256 is signed by the corresponding RemediationEvidence.
    Only evidence already recorded in the registry is eligible. Signatures
    are verified by Milestone 201's injected trust-service contract.
    """
    if not isinstance(assessment, BlockAssessment):
        raise ValueError("BlockAssessment required")
    if not isinstance(registry, PersistentBlockerRegistry):
        raise ValueError("PersistentBlockerRegistry required")
    registry.verify_chain()
    if not isinstance(artifact_bytes_by_evidence_id, Mapping):
        raise ValueError("artifact byte mapping required")
    rows = tuple(evidence)
    recorded = _registry_evidence(registry)
    seen = set()
    validations = []
    eligible = []
    for item in rows:
        if not isinstance(item, RemediationEvidence):
            raise ValueError("RemediationEvidence records required")
        item.validate()
        if item.problem_id != assessment.problem_id:
            raise ValueError("cross-problem evidence is not permitted")
        if item.evidence_id in seen:
            raise ValueError("duplicate evidence ID")
        seen.add(item.evidence_id)
        _safe_artifact_id(item.evidence_id)
        blockers = []
        raw = artifact_bytes_by_evidence_id.get(item.evidence_id)
        supplied = isinstance(raw, bytes)
        nonempty = supplied and len(raw) > 0
        computed = _sha256(raw) if supplied else ""
        matches = supplied and nonempty and computed == item.artifact_sha256
        if not supplied:
            blockers.append("ARTIFACT_BYTES_MISSING_OR_NOT_BYTES")
        elif not nonempty:
            blockers.append("ARTIFACT_BYTES_EMPTY")
        elif not matches:
            blockers.append("ARTIFACT_DIGEST_MISMATCH")
        stored = recorded.get(item.evidence_id)
        registry_ok = stored == asdict(item)
        if not registry_ok:
            blockers.append("EVIDENCE_NOT_EXACTLY_RECORDED_IN_REGISTRY")
        validation = ArtifactValidation(
            item.evidence_id, supplied, nonempty, item.artifact_sha256,
            computed, matches, registry_ok, tuple(blockers),
        )
        validations.append(validation)
        if validation.accepted_for_assessment:
            eligible.append(item)

    upstream = registry.reassess_gate(
        event_id="milestone203:" + _sha256(_canonical({
            "problem_id": assessment.problem_id,
            "evidence_ids": [x.evidence_id for x in rows],
            "artifact_digests": [x.computed_sha256 for x in validations],
        }))[:24],
        assessment=assessment,
        evidence=tuple(eligible),
        trusted_signature_verifier=trusted_signature_verifier,
        required_independent_organizations=required_independent_organizations,
    )
    accepted = tuple(
        eid for rem in upstream.remediations
        if rem.status == "REMEDIATION_ACCEPTED"
        for eid in rem.verified_evidence_ids
    )
    rejected = tuple(x.evidence_id for x in validations if x.evidence_id not in accepted)
    decision = (
        "REMEDIATION_EVIDENCE_VALIDATED_REQUIRES_FINAL_REVIEW"
        if upstream.decision == "REMEDIATION_COMPLETE_REQUIRES_FINAL_REVIEW"
        else "BLOCKED_REMEDIATION_EVIDENCE_INCOMPLETE"
    )
    payload = {
        "problem_id": assessment.problem_id,
        "gate_ids": [x.gate_id for x in assessment.blockers],
        "artifact_validations": [asdict(x) for x in validations],
        "accepted_evidence_ids": accepted,
        "rejected_evidence_ids": rejected,
        "upstream_assessment": asdict(upstream),
        "decision": decision, "proof_validity": PROOF_VALIDITY,
        "theorem_resolution": THEOREM_RESOLUTION, "claim_state_mutated": False,
    }
    return RemediationValidationReport(
        assessment.problem_id, tuple(x.gate_id for x in assessment.blockers),
        tuple(validations), accepted, rejected, upstream, decision,
        _sha256(_canonical(payload)),
    )


def validate_six_problem_remediation_portfolio(
    assessments: Iterable[BlockAssessment],
    evidence_by_problem: Mapping[str, Iterable[RemediationEvidence]],
    artifact_bytes_by_problem: Mapping[str, Mapping[str, bytes]],
    registries: Mapping[str, PersistentBlockerRegistry],
    *,
    trusted_signature_verifier=None,
    required_independent_organizations: int = 2,
):
    """Validate all six dossiers in canonical order; absent inputs stay blocked."""
    from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS
    rows = tuple(assessments)
    by_problem = {x.problem_id: x for x in rows}
    if len(by_problem) != len(rows) or tuple(by_problem) != OPEN_PROBLEM_IDS:
        raise ValueError("exactly six assessments in canonical problem order required")
    for mapping, name in (
        (evidence_by_problem, "evidence_by_problem"),
        (artifact_bytes_by_problem, "artifact_bytes_by_problem"),
        (registries, "registries"),
    ):
        if not isinstance(mapping, Mapping) or set(mapping) - set(OPEN_PROBLEM_IDS):
            raise ValueError(name + " must be a canonical problem mapping")
    reports = []
    for problem_id in OPEN_PROBLEM_IDS:
        registry = registries.get(problem_id)
        if registry is None:
            reports.append((problem_id, "BLOCKED_REGISTRY_MISSING", (), ()))
            continue
        report = validate_remediation_artifacts(
            by_problem[problem_id], evidence_by_problem.get(problem_id, ()),
            artifact_bytes_by_problem.get(problem_id, {}), registry,
            trusted_signature_verifier=trusted_signature_verifier,
            required_independent_organizations=required_independent_organizations,
        )
        reports.append((problem_id, report.decision,
                        report.accepted_evidence_ids, report.rejected_evidence_ids))
    payload = {
        "problem_reports": reports, "expected_problem_ids": OPEN_PROBLEM_IDS,
        "proof_validity": PROOF_VALIDITY, "theorem_resolution": THEOREM_RESOLUTION,
        "claim_state_mutated": False,
    }
    return {
        "problem_reports": tuple(reports),
        "blocked_problem_count": sum(x[1] != "REMEDIATION_EVIDENCE_VALIDATED_REQUIRES_FINAL_REVIEW" for x in reports),
        "report_sha256": _sha256(_canonical(payload)),
        "proof_validity": PROOF_VALIDITY,
        "theorem_resolution": THEOREM_RESOLUTION,
        "claim_state_mutated": False,
    }
