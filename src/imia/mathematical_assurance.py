"""Fail-closed claim-level mathematical assurance contract for IMIA.

This gate assesses completeness and evidence status; it does not prove claims.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

SCHEMA = "imia.mathematical-claim/1.0"
CLAIM_TYPES = {
    "COMPUTATIONAL_OBSERVATION", "EMPIRICAL_RESULT", "SYMBOLIC_IDENTITY",
    "FORMAL_THEOREM", "CONJECTURE",
}
SHA256 = re.compile(r"^[a-fA-F0-9]{64}$")
VALID_OBLIGATION = {"DISCHARGED", "OPEN", "NOT_APPLICABLE", "FAILED"}


def assess_mathematical_claim(claim: Mapping[str, Any]) -> dict[str, Any]:
    """Return review eligibility and explicit blockers; never certify truth."""
    blockers: list[str] = []
    if not isinstance(claim, Mapping):
        return {"eligible_for_review": False, "blockers": ["CLAIM_NOT_MAPPING"],
                "disposition": "BLOCKED", "scientific_truth_asserted": False}
    required = ("schema", "claim_id", "claim_type", "statement", "domain",
                "assumptions", "derivation", "proof_obligations",
                "counterexample_search", "independent_check", "validation",
                "provenance", "limitations")
    for key in required:
        if key not in claim:
            blockers.append(f"MISSING_{key.upper()}")
    if blockers:
        return {"eligible_for_review": False, "blockers": blockers,
                "disposition": "BLOCKED", "scientific_truth_asserted": False}
    if claim["schema"] != SCHEMA:
        blockers.append("SCHEMA_MISMATCH")
    kind = claim["claim_type"]
    if kind not in CLAIM_TYPES:
        blockers.append("UNKNOWN_CLAIM_TYPE")
    for key in ("claim_id", "statement", "domain"):
        if not isinstance(claim[key], str) or not claim[key].strip():
            blockers.append(f"INVALID_{key.upper()}")
    if not isinstance(claim["assumptions"], list) or not claim["assumptions"] or not all(
        isinstance(x, str) and x.strip() for x in claim["assumptions"]
    ):
        blockers.append("ASSUMPTIONS_MUST_BE_EXPLICIT")
    derivation = claim["derivation"]
    if not isinstance(derivation, Mapping) or not derivation.get("method") or not SHA256.fullmatch(
        str(derivation.get("artifact_sha256", ""))
    ):
        blockers.append("DERIVATION_ARTIFACT_INCOMPLETE")
    obligations = claim["proof_obligations"]
    if not isinstance(obligations, list) or not obligations:
        blockers.append("PROOF_OBLIGATIONS_REQUIRED")
    else:
        ids: set[str] = set()
        for item in obligations:
            if not isinstance(item, Mapping) or not item.get("id") or not item.get("description"):
                blockers.append("MALFORMED_PROOF_OBLIGATION")
                continue
            if item["id"] in ids:
                blockers.append("DUPLICATE_PROOF_OBLIGATION_ID")
            ids.add(item["id"])
            if item.get("status") not in VALID_OBLIGATION:
                blockers.append("UNKNOWN_PROOF_OBLIGATION_STATUS")
            elif item["status"] in {"OPEN", "FAILED"}:
                blockers.append(f"UNRESOLVED_PROOF_OBLIGATION:{item['id']}")
    search = claim["counterexample_search"]
    if not isinstance(search, Mapping) or not search.get("method") or not search.get("scope"):
        blockers.append("COUNTEREXAMPLE_SEARCH_UNSPECIFIED")
    elif search.get("status") != "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE":
        blockers.append("COUNTEREXAMPLE_SEARCH_NOT_CLEAR")
    independent = claim["independent_check"]
    if not isinstance(independent, Mapping) or independent.get("status") not in {
        "PASSED", "JUSTIFIED_EXCEPTION"
    }:
        blockers.append("INDEPENDENT_CHECK_NOT_PASSED")
    elif independent.get("status") == "JUSTIFIED_EXCEPTION" and not independent.get("exception_rationale"):
        blockers.append("INDEPENDENCE_EXCEPTION_UNJUSTIFIED")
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
                if not validation.get(key):
                    blockers.append(f"FORMAL_PROOF_MISSING_{key.upper()}")
        elif kind != "CONJECTURE" and validation.get("formal_proof") not in {
            "NOT_APPLICABLE", "NOT_VERIFIED", "KERNEL_VERIFIED"
        }:
            blockers.append("FORMAL_PROOF_STATUS_INVALID")
    provenance = claim["provenance"]
    if not isinstance(provenance, list) or not provenance:
        blockers.append("PROVENANCE_REQUIRED")
    elif any(not isinstance(x, Mapping) or not x.get("kind") or not x.get("reference")
             for x in provenance):
        blockers.append("PROVENANCE_ENTRY_INCOMPLETE")
    if not isinstance(claim["limitations"], list):
        blockers.append("LIMITATIONS_MUST_BE_LIST")
    if isinstance(search, Mapping) and search.get("status") == "COUNTEREXAMPLE_FOUND":
        blockers.append("COUNTEREXAMPLE_FOUND")
    return {
        "schema": "imia.mathematical-assurance-result/1.0",
        "claim_id": claim.get("claim_id"),
        "eligible_for_review": not blockers,
        "disposition": "ELIGIBLE_FOR_HUMAN_REVIEW" if not blockers else "BLOCKED",
        "blockers": sorted(set(blockers)),
        "scientific_truth_asserted": False,
        "theorem_certified": False,
        "epistemic_state_mutated": False,
    }
