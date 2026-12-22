"""Evidence-bounded formal proof and independent reproduction dossier checks.

This module validates the shape and internal consistency of submitted verification
records. It does not execute Lean/Coq/Z3, authenticate attestations, or certify truth.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re
from typing import Any, Mapping, Sequence


DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
SUPPORTED_BACKENDS = {"lean", "coq", "z3"}


def _digest_ok(value: Any) -> bool:
    return isinstance(value, str) and bool(DIGEST_RE.fullmatch(value))


def _canonical_digest(value: Any) -> str:
    return sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()


def _record_error(errors: list[str], prefix: str, condition: bool, message: str) -> None:
    if not condition:
        errors.append(f"{prefix}:{message}")


def validate_theory_validation_dossier(
    dossier: Mapping[str, Any],
    *,
    min_independent_reproductions: int = 2,
) -> dict[str, Any]:
    """Assess submitted proof/reproduction records without granting acceptance.

    Required top-level fields: claim_id, artifact_sha256, proof_obligations,
    formal_checks, replications. A formal check is only a reported tool result;
    a replication is only a reported independent run. External authentication
    and governance review remain mandatory.
    """
    if not isinstance(dossier, Mapping):
        raise ValueError("dossier must be an object")
    if type(min_independent_reproductions) is not int or min_independent_reproductions < 2:
        raise ValueError("at least two independent reproductions are required")

    errors: list[str] = []
    claim_id = dossier.get("claim_id")
    artifact_digest = dossier.get("artifact_sha256")
    _record_error(errors, "claim", isinstance(claim_id, str) and bool(claim_id.strip()),
                  "non-empty claim_id required")
    _record_error(errors, "artifact", _digest_ok(artifact_digest),
                  "artifact_sha256 must be lowercase SHA-256")

    obligations = dossier.get("proof_obligations")
    if not isinstance(obligations, list) or not obligations:
        errors.append("proof_obligations:non-empty list required")
        obligations = []
    obligation_ids = []
    for i, obligation in enumerate(obligations):
        if not isinstance(obligation, Mapping):
            errors.append(f"proof_obligations[{i}]:must be an object")
            continue
        oid, statement, source_digest = (
            obligation.get("id"), obligation.get("statement"), obligation.get("source_sha256")
        )
        if not isinstance(oid, str) or not oid.strip():
            errors.append(f"proof_obligations[{i}]:id required")
        else:
            obligation_ids.append(oid)
        if not isinstance(statement, str) or not statement.strip():
            errors.append(f"proof_obligations[{i}]:statement required")
        if not _digest_ok(source_digest):
            errors.append(f"proof_obligations[{i}]:valid source_sha256 required")
    if len(set(obligation_ids)) != len(obligation_ids):
        errors.append("proof_obligations:duplicate IDs")

    formal_checks = dossier.get("formal_checks")
    if not isinstance(formal_checks, list):
        errors.append("formal_checks:list required")
        formal_checks = []
    checked_ids = set()
    reported_passes = []
    for i, check in enumerate(formal_checks):
        if not isinstance(check, Mapping):
            errors.append(f"formal_checks[{i}]:must be an object")
            continue
        oid = check.get("obligation_id")
        backend = check.get("backend")
        proof_digest = check.get("proof_sha256")
        environment_digest = check.get("environment_sha256")
        if oid not in obligation_ids:
            errors.append(f"formal_checks[{i}]:unknown obligation_id")
        if oid in checked_ids:
            errors.append(f"formal_checks[{i}]:duplicate obligation check")
        checked_ids.add(oid)
        if backend not in SUPPORTED_BACKENDS:
            errors.append(f"formal_checks[{i}]:backend must be lean, coq, or z3")
        if not _digest_ok(proof_digest):
            errors.append(f"formal_checks[{i}]:valid proof_sha256 required")
        if not _digest_ok(environment_digest):
            errors.append(f"formal_checks[{i}]:valid environment_sha256 required")
        if type(check.get("exit_code")) is not int:
            errors.append(f"formal_checks[{i}]:integer exit_code required")
        if check.get("reported_result") == "PASS" and check.get("exit_code") == 0:
            reported_passes.append(oid)
        else:
            errors.append(f"formal_checks[{i}]:verification not reported as PASS with exit_code 0")
    missing_checks = sorted(set(obligation_ids) - checked_ids)
    if missing_checks:
        errors.append("formal_checks:missing obligations " + ",".join(missing_checks))

    replications = dossier.get("replications")
    if not isinstance(replications, list):
        errors.append("replications:list required")
        replications = []
    valid_replications = []
    seen_runs = set()
    seen_operators = set()
    for i, replication in enumerate(replications):
        if not isinstance(replication, Mapping):
            errors.append(f"replications[{i}]:must be an object")
            continue
        operator = replication.get("independent_operator_id")
        run_id = replication.get("run_id")
        run_artifact = replication.get("artifact_sha256")
        result_digest = replication.get("result_sha256")
        environment_digest = replication.get("environment_sha256")
        checks = [
            (isinstance(operator, str) and bool(operator.strip()), "independent_operator_id required"),
            (isinstance(run_id, str) and bool(run_id.strip()), "run_id required"),
            (_digest_ok(run_artifact) and run_artifact == artifact_digest,
             "artifact_sha256 must match dossier artifact"),
            (_digest_ok(result_digest), "valid result_sha256 required"),
            (_digest_ok(environment_digest), "valid environment_sha256 required"),
            (replication.get("reported_outcome") == "REPRODUCED",
             "reported_outcome must be REPRODUCED"),
        ]
        for valid, message in checks:
            if not valid:
                errors.append(f"replications[{i}]:{message}")
        if isinstance(run_id, str) and run_id in seen_runs:
            errors.append(f"replications[{i}]:duplicate run_id")
        if isinstance(operator, str) and operator in seen_operators:
            errors.append(f"replications[{i}]:operator is not independent")
        if isinstance(run_id, str):
            seen_runs.add(run_id)
        if isinstance(operator, str):
            seen_operators.add(operator)
        if all(valid for valid, _ in checks):
            valid_replications.append(replication)

    result_digests = {r.get("result_sha256") for r in valid_replications}
    consistent_results = len(result_digests) == 1 and len(valid_replications) >= min_independent_reproductions
    enough_independent = len(valid_replications) >= min_independent_reproductions
    all_obligations_checked = bool(obligation_ids) and set(obligation_ids).issubset(set(reported_passes))

    reported_formal_pass = all_obligations_checked and not any(
        e.startswith("formal_checks[") or e.startswith("formal_checks:") for e in errors
    )
    reported_reproduction = enough_independent and consistent_results

    if errors:
        status = "INCOMPLETE_OR_INVALID"
    elif reported_formal_pass and reported_reproduction:
        status = "READY_FOR_INDEPENDENT_GOVERNANCE_REVIEW"
    else:
        status = "INCONCLUSIVE"

    return {
        "schema": "imia.theory-validation/1.0",
        "claim_id": claim_id,
        "status": status,
        "formal_verification": {
            "status": "PASS_REPORTED" if reported_formal_pass else "NOT_ESTABLISHED",
            "obligations_total": len(obligation_ids),
            "obligations_reported_pass": len(set(reported_passes) & set(obligation_ids)),
            "backends": sorted({c.get("backend") for c in formal_checks
                                if isinstance(c, Mapping) and c.get("backend") in SUPPORTED_BACKENDS}),
        },
        "independent_reproduction": {
            "status": "MATCH_REPORTED" if reported_reproduction else "NOT_ESTABLISHED",
            "valid_replication_records": len(valid_replications),
            "required": min_independent_reproductions,
            "distinct_operators": len(seen_operators),
            "consistent_result_digest": consistent_results,
        },
        "errors": errors,
        "governance": {
            "scientific_acceptance": "NOT_EVALUATED",
            "proof_execution_performed_here": False,
            "attestations_authenticated": False,
            "human_governance_review_required": True,
            "tect_transition_authorized": False,
            "interpretation": (
                "Reported formal-tool passes and reproduction records are internally "
                "consistent dossier claims, not independently authenticated proof or truth."
            ),
        },
        "dossier_digest": _canonical_digest(dict(dossier)),
    }
