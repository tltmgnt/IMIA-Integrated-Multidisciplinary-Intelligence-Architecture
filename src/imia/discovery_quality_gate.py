"""Evidence-gated scientific discovery acceptance for IMIA.

This module scores the completeness of a validation dossier. It does not prove
that a claim is true; scientific support is conditional on supplied evidence and
an independently verified governance decision.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Callable, Mapping


@dataclass(frozen=True)
class DiscoveryPolicy:
    min_independent_replications: int = 2
    min_adversarial_tests: int = 1
    required_evidence_tiers: tuple[str, ...] = ("primary",)
    require_preregistered_method: bool = True
    require_quantified_uncertainty: bool = True
    require_counterevidence_review: bool = True
    require_verified_authority: bool = True


@dataclass(frozen=True)
class GateResult:
    claim_id: str
    status: str
    score: float
    passed_gates: tuple[str, ...]
    failed_gates: tuple[str, ...]
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_discovery(
    dossier: Mapping[str, Any],
    *,
    policy: DiscoveryPolicy | None = None,
    authority_verifier: Callable[[Mapping[str, Any]], bool] | None = None,
) -> GateResult:
    """Evaluate a discovery dossier using hard acceptance gates.

    Expected dossier fields:
      claim_id, hypothesis, artifact_version, provenance_complete,
      reproducibility_package, preregistered_method, uncertainty_quantified,
      counterevidence_reviewed, evidence[], replications[], adversarial_tests[],
      authority_record.

    Evidence items require tier and traceable=True. Replications require
    independent=True and outcome in {reproduced, failed, inconclusive}.
    Adversarial tests require outcome in {passed, failed, inconclusive}.

    A failed replication or adversarial test blocks support. Missing evidence
    yields INCONCLUSIVE. REJECTED is reserved for explicit falsification
    evidence, not merely a failed process or incomplete dossier.
    """
    policy = policy or DiscoveryPolicy()
    claim_id = str(dossier.get("claim_id", "UNSPECIFIED"))
    passed: list[str] = []
    failed: list[str] = []
    warnings: list[str] = []
    limitations = [
        "This gate evaluates dossier quality, not objective truth.",
        "Inputs are assertions unless backed by independently verifiable records.",
        "The authority verifier must be supplied by a trusted external identity system.",
    ]

    def gate(name: str, condition: bool) -> None:
        (passed if condition else failed).append(name)

    gate("claim_identity", bool(claim_id and claim_id != "UNSPECIFIED"))
    gate("hypothesis_defined", bool(str(dossier.get("hypothesis", "")).strip()))
    gate("versioned_artifact", bool(str(dossier.get("artifact_version", "")).strip()))
    gate("provenance_complete", dossier.get("provenance_complete") is True)
    gate("reproducibility_package", dossier.get("reproducibility_package") is True)

    if policy.require_preregistered_method:
        gate("preregistered_method", dossier.get("preregistered_method") is True)
    if policy.require_quantified_uncertainty:
        gate("uncertainty_quantified", dossier.get("uncertainty_quantified") is True)
    if policy.require_counterevidence_review:
        gate("counterevidence_reviewed", dossier.get("counterevidence_reviewed") is True)

    evidence = dossier.get("evidence")
    evidence = evidence if isinstance(evidence, list) else []
    traceable_tiers = {
        item.get("tier") for item in evidence
        if isinstance(item, Mapping) and item.get("traceable") is True
    }
    for tier in policy.required_evidence_tiers:
        gate(f"evidence_tier:{tier}", tier in traceable_tiers)

    replications = dossier.get("replications")
    replications = replications if isinstance(replications, list) else []
    independent = [
        item for item in replications
        if isinstance(item, Mapping) and item.get("independent") is True
    ]
    reproduced = [item for item in independent if item.get("outcome") == "reproduced"]
    failed_replications = [item for item in independent if item.get("outcome") == "failed"]
    gate(
        "independent_replication_threshold",
        len(reproduced) >= policy.min_independent_replications,
    )
    if failed_replications:
        failed.append("no_falsifying_replication")
    else:
        passed.append("no_falsifying_replication")

    adversarial = dossier.get("adversarial_tests")
    adversarial = adversarial if isinstance(adversarial, list) else []
    valid_attacks = [
        item for item in adversarial
        if isinstance(item, Mapping) and item.get("outcome") in
        {"passed", "failed", "inconclusive"}
    ]
    gate("adversarial_test_threshold", len(valid_attacks) >= policy.min_adversarial_tests)
    if any(item.get("outcome") == "failed" for item in valid_attacks):
        failed.append("adversarial_resistance")
    elif valid_attacks and all(item.get("outcome") == "passed" for item in valid_attacks):
        passed.append("adversarial_resistance")
    else:
        failed.append("adversarial_resistance")

    authority_record = dossier.get("authority_record")
    verified_authority = False
    if authority_verifier is not None and isinstance(authority_record, Mapping):
        try:
            verified_authority = authority_verifier(authority_record) is True
        except Exception as exc:  # fail closed
            warnings.append(f"authority_verifier_error:{type(exc).__name__}")
    if policy.require_verified_authority:
        gate("verified_governance_authority", verified_authority)

    all_gates = len(passed) + len(failed)
    score = round((len(passed) / all_gates) * 100, 2) if all_gates else 0.0

    explicit_falsification = dossier.get("falsification_confirmed") is True
    if explicit_falsification:
        status = "REJECTED"
    elif failed:
        status = "INCONCLUSIVE"
    else:
        status = "SUPPORTED"

    if failed:
        warnings.append("Support withheld until every required gate passes.")
    if status == "SUPPORTED":
        warnings.append("SUPPORTED is conditional and version-specific; revalidate on material change.")
    return GateResult(
        claim_id=claim_id,
        status=status,
        score=score,
        passed_gates=tuple(passed),
        failed_gates=tuple(failed),
        warnings=tuple(warnings),
        limitations=tuple(limitations),
    )
