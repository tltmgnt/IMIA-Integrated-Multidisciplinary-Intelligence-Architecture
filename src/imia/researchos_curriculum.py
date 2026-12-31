"""Machine-readable M1-M12 ResearchOS implementation evidence inventory.

Artifact presence is an integration signal only. It does not establish that a
milestone is complete, that tests passed, or that scientific claims are true.
"""
# ruff: noqa: I001 -- keep the future import adjacent to the module docstring.
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


CURRICULUM: tuple[dict[str, Any], ...] = (
    {
        "id": "M1",
        "title": "ResearchOS foundations and append-only event architecture",
        "objective": "Represent claims, evidence, events, identity, and immutable history.",
        "artifacts": [
            "src/imia/research_event_store.py",
            "tests/test_research_event_store.py",
            "docs/CUMULATIVE_ENGINEERING_CURRICULUM.md",
        ],
        "acceptance": [
            "Claim and evidence identities are explicit.",
            "Event replay is idempotent and identity collisions fail closed.",
            "Committed history survives restart and integrity checks detect tampering.",
        ],
    },
    {
        "id": "M2",
        "title": "Evidence quality, verification, and reproducibility",
        "objective": "Evaluate provenance, relevance, sufficiency, independence, and exact-revision evidence.",
        "artifacts": [
            "src/imia/evidence_policy.py",
            "tests/test_evidence_policy.py",
            "docs/evidence-policy.md",
        ],
        "acceptance": [
            "Evidence is bound to a claim, source revision, and verification method.",
            "Missing, stale, contradictory, or non-independent evidence cannot be silently accepted.",
            "A software test result is not treated as mathematical proof.",
        ],
    },
    {
        "id": "M3",
        "title": "Epistemic state machines, TECT-X, and authorization",
        "objective": "Separate assessment, state transition, authorization, execution, and audit.",
        "artifacts": [
            "src/imia/researchos_assurance.py",
            "tests/test_researchos_assurance.py",
            "docs/VERIFICATION_POLICY.md",
        ],
        "acceptance": [
            "Transitions are policy-guarded and fail closed on unknown or stale policy.",
            "Consequential actions require separately scoped human authorization.",
            "Assessment cannot mutate claim state or authorize itself.",
        ],
    },
    {
        "id": "M4",
        "title": "Knowledge graphs, lineage, and dependency propagation",
        "objective": "Trace claims, evidence, dependencies, invalidation, and contradiction paths.",
        "artifacts": [
            "src/imia/dependency_assurance.py",
            "tests/test_dependency_assurance.py",
            "docs/dependency-assurance.md",
        ],
        "acceptance": [
            "Dependency impact is traceable and invalidation preserves history.",
            "Contradictory evidence is retained rather than overwritten.",
            "Affected claims are routed to reassessment.",
        ],
    },
    {
        "id": "M5",
        "title": "Adversarial verification and independent challenge",
        "objective": "Find counterexamples, challenge assumptions, and assess verifier independence.",
        "artifacts": [
            "src/imia/independent_discovery_network.py",
            "tests/test_independent_discovery_network.py",
            "docs/IMIA_OMEGA_UNIVERSAL_ASSURANCE_INTEGRATION.md",
        ],
        "acceptance": [
            "Challenges have explicit identity, provenance, and lifecycle.",
            "A candidate counterexample is independently validated before confirmation.",
            "Agent consensus is not substituted for independent evidence.",
        ],
    },
    {
        "id": "M6",
        "title": "Quantitative assurance, calibration, uncertainty, and risk",
        "objective": "Quantify evidence assurance and predictive calibration without conflating them with truth.",
        "artifacts": [
            "src/imia/calibration.py",
            "tests/test_uncertainty_calibration.py",
            "docs/UNCERTAINTY_AND_CALIBRATION.md",
        ],
        "acceptance": [
            "Calibration metrics retain dataset and model provenance.",
            "Uncertainty and risk are reported separately from evidence assurance.",
            "Mandatory gates cannot be bypassed by a high aggregate score.",
        ],
    },
    {
        "id": "M7",
        "title": "Cryptographic provenance and signed attestations",
        "objective": "Bind evidence to signer identity, key trust, artifact digest, scope, and revision.",
        "artifacts": [
            "src/imia/w27_1_signed_attestation.py",
            "tests/test_w27_1_signed_attestation.py",
            "docs/W27_1_SIGNED_REPRODUCTION_ATTESTATION.md",
        ],
        "acceptance": [
            "Signatures cover canonical, explicitly scoped evidence bytes.",
            "Key scope, validity, revocation, and trust policy are checked.",
            "A valid signature is not represented as proof of the signed claim's truth.",
        ],
    },
    {
        "id": "M8",
        "title": "AI model integration and agent contracts",
        "objective": "Integrate specialist agents through bounded, typed, auditable contracts.",
        "artifacts": [
            "src/imia/agent_network.py",
            "tests/test_agent_network.py",
            "docs/AGENTIC_ENGINEERING_AGENT_ARCHITECTURE.md",
        ],
        "acceptance": [
            "Agent output is treated as a proposal, not accepted knowledge.",
            "Inputs, outputs, model identity, and execution evidence are traceable.",
            "Untrusted agent output cannot bypass host policy or authorization.",
        ],
    },
    {
        "id": "M9",
        "title": "Autonomous research workflows and recovery",
        "objective": "Orchestrate budgeted research loops, experiments, task dependencies, and recovery.",
        "artifacts": [
            "src/imia/open_ended_research_orchestrator.py",
            "tests/test_open_ended_research_orchestrator.py",
            "docs/OPEN_RESEARCH_POLICY_V1.md",
        ],
        "acceptance": [
            "Work is budgeted, bounded, cancellable, and auditable.",
            "Failures and interrupted operations are retained and reconciled.",
            "External effects require a separate authorization boundary.",
        ],
    },
    {
        "id": "M10",
        "title": "Security, governance, and continuous monitoring",
        "objective": "Enforce least privilege, signed policy state, revocation, and monitoring.",
        "artifacts": [
            "src/imia/approval_policy_state.py",
            "tests/test_fi023_approval_policy_state.py",
            "docs/FI023_APPROVAL_POLICY_ANTI_ROLLBACK.md",
        ],
        "acceptance": [
            "Policy rollback, unauthorized updates, and stale trust state fail closed.",
            "Security events and revocations are auditable.",
            "Monitoring findings trigger governed reassessment, not silent acceptance.",
        ],
    },
    {
        "id": "M11",
        "title": "APIs, interfaces, deployment, and operations",
        "objective": "Expose governed capabilities through operator interfaces and reproducible deployment.",
        "artifacts": [
            "src/imia/cli.py",
            "app.py",
            "docs/RESEARCH_APPLICATION.md",
        ],
        "acceptance": [
            "Interfaces expose evidence and limitations rather than unsupported confidence claims.",
            "Operational configuration and dependencies are reproducible.",
            "External integrations are permission-scoped and observable.",
        ],
    },
    {
        "id": "M12",
        "title": "End-to-end validation, release, and independent acceptance",
        "objective": "Validate the integrated lifecycle with exact-head CI, independent reproduction, and release evidence.",
        "artifacts": [
            ".github/workflows/ci.yml",
            "tests/test_research_event_store.py",
            "scripts/validate_curriculum_evidence.py",
        ],
        "acceptance": [
            "Required checks pass on the exact proposed source revision.",
            "Adversarial, recovery, and integration tests are retained as evidence.",
            "Independent review and human release authorization are recorded.",
        ],
    },
)


def audit_curriculum(repo_root: str | Path) -> dict[str, Any]:
    """Inventory milestone artifacts without claiming implementation acceptance."""
    root = Path(repo_root).resolve()
    milestones: list[dict[str, Any]] = []
    for item in CURRICULUM:
        artifact_results = []
        for relative in item["artifacts"]:
            path = root / relative
            exists = path.is_file()
            digest = None
            size = None
            if exists:
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                size = len(data)
            artifact_results.append({
                "path": relative,
                "present": exists,
                "sha256": digest,
                "size_bytes": size,
            })
        present = all(record["present"] for record in artifact_results)
        milestones.append({
            "id": item["id"],
            "title": item["title"],
            "objective": item["objective"],
            "acceptance": list(item["acceptance"]),
            "artifacts": artifact_results,
            "artifact_inventory": (
                "PRESENT_VALIDATION_REQUIRED" if present
                else "MISSING_ARTIFACTS"
            ),
            "assurance_status": "NOT_VERIFIED",
        })

    missing = sum(
        1 for milestone in milestones
        if milestone["artifact_inventory"] == "MISSING_ARTIFACTS"
    )
    return {
        "schema_version": "1.0",
        "report_type": "RESEARCHOS_M1_M12_ARTIFACT_INVENTORY",
        "milestone_count": len(milestones),
        "artifact_inventory_complete": missing == 0,
        "missing_milestone_count": missing,
        "overall_assurance_status": "NOT_VERIFIED",
        "limitations": [
            "Artifact presence does not establish correctness or completeness.",
            "This report does not execute tests or inspect CI check conclusions.",
            "This report does not establish independent reproduction or scientific truth.",
            "Human authorization remains separate from automated assessment.",
        ],
        "milestones": milestones,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = audit_curriculum(args.repo_root)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if report["artifact_inventory_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
