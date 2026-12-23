"""Independent, two-environment reproduction of Lean proof assurance records.

This module compares evidence produced by separately identified environments.
It does not itself provision environments or claim OS-level isolation: callers
must supply independently obtained run records and trustworthy environment IDs.
"""
from __future__ import annotations

import json
from hashlib import sha256
from typing import Any, Mapping

from imia.proof_registry import IndependentReproductionEvidence, ProofRegistry


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def _dependency_fingerprint(record: Mapping[str, Any]) -> str:
    dependencies = record.get("dependencies")
    if not isinstance(dependencies, list):
        return ""
    normalized = []
    for item in dependencies:
        if not isinstance(item, Mapping) or not item.get("sha256"):
            return ""
        normalized.append({"path": str(item.get("path", "")), "sha256": item["sha256"]})
    return _digest(sorted(normalized, key=lambda x: (x["path"], x["sha256"])))


def compare_independent_runs(
    primary: Mapping[str, Any],
    independent: Mapping[str, Any],
    *,
    primary_environment_id: str,
    independent_environment_id: str,
) -> dict[str, Any]:
    """Compare two separately produced Lean execution records fail-closed."""
    if not primary_environment_id.strip() or not independent_environment_id.strip():
        raise ValueError("both environment identifiers must be non-empty")
    if primary_environment_id == independent_environment_id:
        raise ValueError("independent reproduction requires two distinct environment identifiers")

    def extract(record: Mapping[str, Any]) -> dict[str, Any]:
        execution = record.get("execution", {})
        toolchain = record.get("toolchain_inventory", {}).get("lean", {})
        return {
            "source_sha256": record.get("source_sha256"),
            "formal_check_status": execution.get("formal_check_status"),
            "lean_version": toolchain.get("version"),
            "dependencies_sha256": _dependency_fingerprint(record),
            "repository_commit": execution.get("repository_commit"),
        }

    left, right = extract(primary), extract(independent)
    source_hash = left["source_sha256"] if isinstance(left["source_sha256"], str) else ""
    required = ("source_sha256", "formal_check_status", "lean_version", "dependencies_sha256")
    if any(not left[key] or not right[key] for key in required):
        status = "TOOLCHAIN_UNAVAILABLE" if not left["lean_version"] or not right["lean_version"] else "REPRODUCTION_INCOMPLETE"
    elif left["source_sha256"] != right["source_sha256"]:
        status = "REPRODUCTION_MISMATCH"
    elif left["dependencies_sha256"] != right["dependencies_sha256"]:
        status = "DEPENDENCY_ENVIRONMENT_MISMATCH"
    elif left["lean_version"] != right["lean_version"]:
        status = "DEPENDENCY_ENVIRONMENT_MISMATCH"
    elif left["formal_check_status"] != "FORMAL_CHECK_PASSED" or right["formal_check_status"] != "FORMAL_CHECK_PASSED":
        status = "REPRODUCTION_MISMATCH"
    else:
        status = "INDEPENDENT_REPRODUCTION_MATCH"

    comparison = {
        "schema_version": "1.0",
        "status": status,
        "primary_environment_id": primary_environment_id,
        "independent_environment_id": independent_environment_id,
        "primary": left,
        "independent": right,
        "comparisons": {
            "source_match": bool(left["source_sha256"] and left["source_sha256"] == right["source_sha256"]),
            "dependency_manifest_match": bool(left["dependencies_sha256"] and left["dependencies_sha256"] == right["dependencies_sha256"]),
            "lean_version_match": bool(left["lean_version"] and left["lean_version"] == right["lean_version"]),
            "both_formal_checks_passed": left["formal_check_status"] == right["formal_check_status"] == "FORMAL_CHECK_PASSED",
            "repository_commit_match": left["repository_commit"] == right["repository_commit"],
        },
        "assurance_boundary": {
            "distinct_environment_ids_are_caller_asserted": True,
            "environment_isolation_independently_attested": False,
            "axiom_audit_comparison_included": False,
            "scientific_claim_accepted": False,
            "tect_x_automatic_promotion": False,
        },
    }
    comparison["comparison_sha256"] = _digest(comparison)
    return comparison


def register_independent_reproduction(
    registry: ProofRegistry,
    *,
    evidence_id: str,
    comparison: Mapping[str, Any],
) -> ProofRegistry:
    """Persist a comparison in ProofRegistry without promoting the linked claim."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not evidence_id.strip():
        raise ValueError("evidence_id must be non-empty")
    if any(item.id == evidence_id for item in registry.independent_reproductions):
        raise ValueError(f"duplicate independent-reproduction id: {evidence_id}")
    status = comparison.get("status")
    allowed = {
        "INDEPENDENT_REPRODUCTION_MATCH", "REPRODUCTION_MISMATCH",
        "DEPENDENCY_ENVIRONMENT_MISMATCH", "REPRODUCTION_INCOMPLETE",
        "TOOLCHAIN_UNAVAILABLE", "ATTESTATION_INVALID",
        "INDEPENDENCE_NOT_ESTABLISHED", "AXIOM_SET_DISAGREEMENT",
    }
    if status not in allowed:
        raise ValueError("comparison has an invalid reproduction status")
    primary_id = str(comparison.get("primary_environment_id", ""))
    independent_id = str(comparison.get("independent_environment_id", ""))
    if not primary_id or not independent_id or primary_id == independent_id:
        raise ValueError("comparison must identify two distinct environments")
    source_hash = str(comparison.get("primary", {}).get("source_sha256", ""))
    comparison_hash = str(comparison.get("comparison_sha256", ""))
    for digest in (source_hash, comparison_hash):
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            raise ValueError("comparison and source must contain SHA-256 digests")
    item = IndependentReproductionEvidence(
        id=evidence_id, primary_environment_id=primary_id,
        independent_environment_id=independent_id, status=status,
        source_sha256=source_hash, comparison_sha256=comparison_hash,
        record=dict(comparison),
    )
    updated = ProofRegistry(
        claims=list(registry.claims), assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies), formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),
        independent_reproductions=list(registry.independent_reproductions) + [item],
        kernel_consensus=list(registry.kernel_consensus),
        adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses),
    )
    final_errors = updated.validate()
    if final_errors:
        raise ValueError("independent reproduction failed registry validation: " + "; ".join(final_errors))
    return updated


# --- Milestone 32: authenticated cross-runner attestations -----------------
import hmac


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(
        char in "0123456789abcdef" for char in value.lower()
    )


def _secret_bytes(secret: str | bytes) -> bytes:
    value = secret.encode("utf-8") if isinstance(secret, str) else secret
    if not isinstance(value, bytes) or len(value) < 32:
        raise ValueError("attestation keys must contain at least 32 bytes")
    return value


def sign_run_attestation(
    report: Mapping[str, Any], *, runner_id: str, environment_id: str,
    key_id: str, secret: str | bytes, challenge_id: str,
) -> dict[str, Any]:
    """Create an HMAC-authenticated report from a separately operated runner.

    The caller is responsible for collecting the report on that runner. HMAC
    authenticates the report to a configured trust root; it does not prove that
    the runner was honest or that its host/container was uncompromised.
    """
    for name, value in (("runner_id", runner_id), ("environment_id", environment_id),
                        ("key_id", key_id), ("challenge_id", challenge_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty")
    if not isinstance(report, Mapping):
        raise TypeError("report must be a mapping")
    payload = {
        "schema": "imia.signed-run-attestation/1.0",
        "runner_id": runner_id, "environment_id": environment_id,
        "key_id": key_id, "challenge_id": challenge_id,
        "report": dict(report),
    }
    signature = hmac.new(_secret_bytes(secret), _canonical(payload), "sha256").hexdigest()
    return {**payload, "signature_hmac_sha256": signature}


def verify_run_attestation(
    envelope: Mapping[str, Any], *, trusted_keys: Mapping[str, str | bytes],
    expected_challenge_id: str,
) -> dict[str, Any]:
    """Verify envelope authentication and required execution/environment fields."""
    if not isinstance(envelope, Mapping):
        return {"valid": False, "errors": ["attestation must be a mapping"]}
    errors = []
    payload = {key: envelope.get(key) for key in (
        "schema", "runner_id", "environment_id", "key_id", "challenge_id", "report"
    )}
    if payload["schema"] != "imia.signed-run-attestation/1.0":
        errors.append("unsupported attestation schema")
    for field in ("runner_id", "environment_id", "key_id", "challenge_id"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            errors.append(f"{field} missing")
    if payload["challenge_id"] != expected_challenge_id:
        errors.append("challenge id mismatch")
    key_id = payload["key_id"]
    secret = trusted_keys.get(key_id) if isinstance(key_id, str) else None
    if secret is None:
        errors.append("untrusted signing key")
    signature = envelope.get("signature_hmac_sha256")
    if not _is_sha256(signature):
        errors.append("invalid signature encoding")
    elif secret is not None:
        try:
            expected = hmac.new(_secret_bytes(secret), _canonical(payload), "sha256").hexdigest()
            if not hmac.compare_digest(signature, expected):
                errors.append("signature verification failed")
        except (TypeError, ValueError):
            errors.append("invalid trust-root key")
    report = payload["report"]
    if not isinstance(report, Mapping):
        errors.append("report missing")
        report = {}
    execution = report.get("execution", {})
    toolchain = report.get("toolchain_inventory", {})
    lean = toolchain.get("lean", {}) if isinstance(toolchain, Mapping) else {}
    environment = report.get("environment_attestation", {})
    if not _is_sha256(report.get("source_sha256")):
        errors.append("source_sha256 missing or invalid")
    if not isinstance(execution, Mapping) or not execution.get("formal_check_status"):
        errors.append("formal check status missing")
    if not isinstance(lean, Mapping) or not lean.get("version"):
        errors.append("Lean version missing")
    dependencies = report.get("dependencies")
    if not isinstance(dependencies, list) or any(
        not isinstance(item, Mapping) or not item.get("path") or not _is_sha256(item.get("sha256"))
        for item in dependencies
    ):
        errors.append("dependency manifest incomplete")
    if not isinstance(environment, Mapping) or environment.get("isolation_attested") is not True:
        errors.append("independent isolation attestation missing")
    elif not _is_sha256(environment.get("environment_fingerprint_sha256")):
        errors.append("environment fingerprint missing or invalid")
    audit = report.get("axiom_audit")
    if not isinstance(audit, Mapping) or audit.get("source_sha256") != report.get("source_sha256") or not _is_sha256(audit.get("audit_sha256")) or not isinstance(audit.get("axioms"), list) or audit.get("status") != "AXIOM_AUDIT_COMPLETE" or audit.get("axiom_set_complete") is not True:
        errors.append("source-bound complete axiom audit missing")
    elif _digest({key: value for key, value in audit.items() if key != "audit_sha256"}) != audit.get("audit_sha256"):
        errors.append("axiom audit digest mismatch")
    return {
        "valid": not errors, "errors": sorted(set(errors)),
        "runner_id": payload["runner_id"], "environment_id": payload["environment_id"],
        "key_id": payload["key_id"], "challenge_id": payload["challenge_id"],
        "trust_key_fingerprint_sha256": sha256(_secret_bytes(secret)).hexdigest() if secret is not None and not errors else None,
        "report": dict(report),
    }


def compare_attested_independent_runs(
    primary: Mapping[str, Any], independent: Mapping[str, Any], *,
    trusted_keys: Mapping[str, str | bytes], challenge_id: str,
) -> dict[str, Any]:
    """Compare two signed reports; fail closed on trust or independence gaps."""
    left = verify_run_attestation(primary, trusted_keys=trusted_keys,
                                  expected_challenge_id=challenge_id)
    right = verify_run_attestation(independent, trusted_keys=trusted_keys,
                                   expected_challenge_id=challenge_id)
    errors = left["errors"] + right["errors"]
    if not left["valid"] or not right["valid"]:
        status = "ATTESTATION_INVALID"
    elif (left["runner_id"] == right["runner_id"]
          or left["environment_id"] == right["environment_id"]
          or left["key_id"] == right["key_id"]
          or left["trust_key_fingerprint_sha256"] == right["trust_key_fingerprint_sha256"]
          or left["report"]["environment_attestation"]["environment_fingerprint_sha256"]
             == right["report"]["environment_attestation"]["environment_fingerprint_sha256"]):
        status = "INDEPENDENCE_NOT_ESTABLISHED"
    else:
        a, b = left["report"], right["report"]
        ax, bx = a["axiom_audit"], b["axiom_audit"]
        if a["source_sha256"] != b["source_sha256"]:
            status = "REPRODUCTION_MISMATCH"
        elif _dependency_fingerprint(a) != _dependency_fingerprint(b) or (
            a["toolchain_inventory"]["lean"]["version"] != b["toolchain_inventory"]["lean"]["version"]
        ):
            status = "DEPENDENCY_ENVIRONMENT_MISMATCH"
        elif sorted(set(ax["axioms"])) != sorted(set(bx["axioms"])) or ax["audit_sha256"] != bx["audit_sha256"]:
            status = "AXIOM_SET_DISAGREEMENT"
        elif (a["execution"]["formal_check_status"] != "FORMAL_CHECK_PASSED"
              or b["execution"]["formal_check_status"] != "FORMAL_CHECK_PASSED"):
            status = "REPRODUCTION_MISMATCH"
        else:
            status = "INDEPENDENT_REPRODUCTION_MATCH"
    comparison = {
        "schema_version": "2.0", "status": status,
        "primary_environment_id": left.get("environment_id", "invalid-primary"),
        "independent_environment_id": right.get("environment_id", "invalid-independent"),
        "primary_runner_id": left.get("runner_id"), "independent_runner_id": right.get("runner_id"),
        "primary_key_id": left.get("key_id"), "independent_key_id": right.get("key_id"),
        "challenge_id": challenge_id, "attestation_errors": sorted(set(errors)),
        "primary": {"source_sha256": left.get("report", {}).get("source_sha256", "")},
        "independent": {"source_sha256": right.get("report", {}).get("source_sha256", "")},
        "attestations_verified": left["valid"] and right["valid"],
        "independence_policy": {
            "distinct_runner_ids_required": True, "distinct_environment_ids_required": True,
            "distinct_trust_key_ids_required": True,
            "isolation_is_signed_runner_assertion_not_hardware_proof": True,
        },
        "claim_acceptance": False, "automatic_claim_promotion": False,
    }
    comparison["comparison_sha256"] = _digest(comparison)
    return comparison
