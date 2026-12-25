"""Fail-closed claim-level mathematical assurance; never certify truth."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

SCHEMA = "imia.mathematical-claim/1.0"
CLAIM_TYPES = {"COMPUTATIONAL_OBSERVATION", "EMPIRICAL_RESULT", "SYMBOLIC_IDENTITY", "FORMAL_THEOREM", "CONJECTURE"}
SHA256 = re.compile(r"^[a-fA-F0-9]{64}$")


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _digest(value: Any) -> bool:
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def assess_mathematical_claim(claim: Mapping[str, Any]) -> dict[str, Any]:
    """Assess dossier completeness for human review; does not prove the claim."""
    blockers: list[str] = []
    if not isinstance(claim, Mapping):
        return _result(None, ["CLAIM_NOT_MAPPING"])
    required = ("schema", "claim_id", "claim_type", "statement", "domain", "assumptions",
                "derivation", "proof_obligations", "counterexample_search", "independent_check",
                "validation", "provenance", "limitations", "class_evidence")
    blockers.extend(f"MISSING_{key.upper()}" for key in required if key not in claim)
    if blockers:
        return _result(claim.get("claim_id"), blockers)
    kind = claim["claim_type"]
    if claim["schema"] != SCHEMA:
        blockers.append("SCHEMA_MISMATCH")
    if not isinstance(kind, str) or kind not in CLAIM_TYPES:
        blockers.append("UNKNOWN_CLAIM_TYPE")
    for key in ("claim_id", "statement", "domain"):
        if not _nonempty(claim[key]):
            blockers.append(f"INVALID_{key.upper()}")
    assumptions = claim["assumptions"]
    if not isinstance(assumptions, list) or not assumptions or any(not _nonempty(x) for x in assumptions):
        blockers.append("ASSUMPTIONS_MUST_BE_EXPLICIT")
    derivation = claim["derivation"]
    if not isinstance(derivation, Mapping) or not _nonempty(derivation.get("method")) or not _digest(derivation.get("artifact_sha256")):
        blockers.append("DERIVATION_ARTIFACT_INCOMPLETE")
    obligations = claim["proof_obligations"]
    if not isinstance(obligations, list) or not obligations:
        blockers.append("PROOF_OBLIGATIONS_REQUIRED")
    else:
        ids: set[str] = set()
        for item in obligations:
            if not isinstance(item, Mapping) or not _nonempty(item.get("id")) or not _nonempty(item.get("description")):
                blockers.append("MALFORMED_PROOF_OBLIGATION")
                continue
            if item["id"] in ids:
                blockers.append("DUPLICATE_PROOF_OBLIGATION_ID")
            ids.add(item["id"])
            status = item.get("status")
            if status not in {"DISCHARGED", "NOT_APPLICABLE"}:
                blockers.append(f"UNRESOLVED_PROOF_OBLIGATION:{item['id']}")
            elif status == "NOT_APPLICABLE" and not _nonempty(item.get("rationale")):
                blockers.append(f"NOT_APPLICABLE_WITHOUT_RATIONALE:{item['id']}")
    search = claim["counterexample_search"]
    if not isinstance(search, Mapping) or not _nonempty(search.get("method")) or not _nonempty(search.get("scope")):
        blockers.append("COUNTEREXAMPLE_SEARCH_UNSPECIFIED")
    elif search.get("status") != "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE":
        blockers.append("COUNTEREXAMPLE_SEARCH_NOT_CLEAR")
    independent = claim["independent_check"]
    if not isinstance(independent, Mapping) or not _nonempty(independent.get("method")):
        blockers.append("INDEPENDENT_CHECK_UNSPECIFIED")
    elif independent.get("status") == "PASSED":
        if not _digest(independent.get("artifact_sha256")):
            blockers.append("INDEPENDENT_CHECK_ARTIFACT_MISSING")
    elif independent.get("status") == "JUSTIFIED_EXCEPTION":
        if not _nonempty(independent.get("exception_rationale")):
            blockers.append("INDEPENDENCE_EXCEPTION_UNJUSTIFIED")
    else:
        blockers.append("INDEPENDENT_CHECK_NOT_PASSED")
    validation = claim["validation"]
    if not isinstance(validation, Mapping):
        blockers.append("VALIDATION_RECORD_MALFORMED")
    else:
        if validation.get("software_tests") not in {"PASSED", "NOT_APPLICABLE"}:
            blockers.append("SOFTWARE_TESTS_NOT_PASSED")
        if validation.get("mathematical_review") != "PASSED":
            blockers.append("MATHEMATICAL_REVIEW_NOT_PASSED")
        if kind == "FORMAL_THEOREM":
            if validation.get("formal_proof") != "KERNEL_VERIFIED":
                blockers.append("FORMAL_PROOF_NOT_KERNEL_VERIFIED")
            for key in ("prover", "prover_version", "trusted_kernel"):
                if not _nonempty(validation.get(key)):
                    blockers.append(f"FORMAL_PROOF_MISSING_{key.upper()}")
            if not _digest(claim["class_evidence"].get("proof_artifact_sha256", "") if isinstance(claim["class_evidence"], Mapping) else ""):
                blockers.append("FORMAL_PROOF_ARTIFACT_MISSING")
    evidence = claim["class_evidence"]
    if not isinstance(evidence, Mapping):
        blockers.append("CLASS_EVIDENCE_MALFORMED")
    elif isinstance(kind, str):
        if kind == "COMPUTATIONAL_OBSERVATION":
            for key in ("protocol_sha256", "input_sha256", "output_sha256"):
                if not _digest(evidence.get(key)):
                    blockers.append(f"COMPUTATIONAL_EVIDENCE_MISSING_{key.upper()}")
            if evidence.get("execution_reproducible") is not True:
                blockers.append("EXECUTION_NOT_REPRODUCIBLE")
        elif kind == "EMPIRICAL_RESULT":
            for key in ("estimand", "design", "uncertainty", "controls", "sensitivity_analysis"):
                if not _nonempty(evidence.get(key)):
                    blockers.append(f"EMPIRICAL_EVIDENCE_MISSING_{key.upper()}")
            if evidence.get("independent_reproduction_status") not in {"PLAN_RECORDED", "REPRODUCED"}:
                blockers.append("INDEPENDENT_REPRODUCTION_NOT_DOCUMENTED")
        elif kind == "SYMBOLIC_IDENTITY":
            if not _nonempty(evidence.get("exact_expression")):
                blockers.append("EXACT_EXPRESSION_MISSING")
            if not isinstance(evidence.get("domain_checks"), list) or not evidence["domain_checks"] or any(not _nonempty(x) for x in evidence["domain_checks"]):
                blockers.append("DOMAIN_CHECKS_MISSING")
            for key in ("singularity_checks", "independent_cas_or_hand_derivation"):
                if not _nonempty(evidence.get(key)):
                    blockers.append(f"SYMBOLIC_EVIDENCE_MISSING_{key.upper()}")
        elif kind == "CONJECTURE":
            if not _nonempty(evidence.get("supporting_evidence")):
                blockers.append("CONJECTURE_SUPPORTING_EVIDENCE_MISSING")
            if evidence.get("disposition") != "CONJECTURE":
                blockers.append("CONJECTURE_DISPOSITION_MUST_REMAIN_CONJECTURE")
    provenance = claim["provenance"]
    if not isinstance(provenance, list) or not provenance or any(
        not isinstance(x, Mapping) or not _nonempty(x.get("kind")) or not _nonempty(x.get("reference"))
        for x in provenance
    ):
        blockers.append("PROVENANCE_INCOMPLETE")
    if not isinstance(claim["limitations"], list) or any(not _nonempty(x) for x in claim["limitations"]):
        blockers.append("LIMITATIONS_MUST_BE_EXPLICIT_LIST")
    return _result(claim.get("claim_id"), blockers)


def _result(claim_id: Any, blockers: list[str]) -> dict[str, Any]:
    unique = sorted(set(blockers))
    return {
        "schema": "mathematical-assurance-result/1.0",
        "claim_id": claim_id,
        "eligible_for_review": not unique,
        "disposition": "ELIGIBLE_FOR_HUMAN_REVIEW" if not unique else "BLOCKED",
        "blockers": unique,
        "scientific_truth_asserted": False,
        "theorem_certified": False,
        "epistemic_state_mutated": False,
    }
