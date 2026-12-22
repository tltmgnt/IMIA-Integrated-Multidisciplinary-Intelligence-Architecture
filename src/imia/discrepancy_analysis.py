"""Evidence-bounded analysis of scientific reproduction discrepancies.

This module classifies observed differences and ranks diagnostic hypotheses.
It does not infer scientific causation or execute diagnostic experiments.
"""
from datetime import datetime, timezone
from .reproduction_engine import ReproductionError, ReproductionEngine


DIMENSIONS = {
    "code": ("code_digest", "CODE_MISMATCH"),
    "data": ("dataset_digest", "DATA_MISMATCH"),
    "environment": ("environment_digest", "ENVIRONMENT_MISMATCH"),
    "output": ("output_digest", "OUTPUT_MISMATCH"),
}
DIAGNOSTIC_FIELDS = {
    "methodology": "methodology",
    "measurement": "measurement",
}


def _nonempty_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ReproductionError(field + " must be a non-empty string")
    return value.strip()


def analyze_discrepancy(expected_manifest, observed_run, *,
                        diagnostic_observations=None, prior_claim_state=None,
                        analyzed_at=None):
    """Create a deterministic, evidence-linked discrepancy dossier.

    expected_manifest is the preregistered reproduction manifest; observed_run
    is a persisted ReproductionEngine record. Diagnostic observations are
    explicitly supplied facts, not model-generated assertions.
    """
    expected_manifest_digest = ReproductionEngine.validate_manifest(expected_manifest)
    if not isinstance(observed_run, dict):
        raise ReproductionError("observed_run must be a reproduction record")
    if observed_run.get("claim_id") != expected_manifest.get("claim_id"):
        raise ReproductionError("claim_id mismatch")
    if observed_run.get("experiment_id") != expected_manifest.get("experiment_id"):
        raise ReproductionError("experiment_id mismatch")
    if observed_run.get("manifest_digest") != expected_manifest_digest:
        raise ReproductionError("observed run is not bound to expected manifest")
    if observed_run.get("status") not in {"REPRODUCED", "FAILED", "INCONCLUSIVE"}:
        raise ReproductionError("unsupported reproduction disposition")
    observations = diagnostic_observations or {}
    if not isinstance(observations, dict):
        raise ReproductionError("diagnostic_observations must be an object")
    for key, value in observations.items():
        if key not in {"methodology", "measurement"}:
            raise ReproductionError("unsupported diagnostic dimension: " + str(key))
        if not isinstance(value, dict):
            raise ReproductionError(key + " observation must be an object")
        if not isinstance(value.get("evidence_refs", []), list):
            raise ReproductionError("evidence_refs must be a list")
        for ref in value.get("evidence_refs", []):
            _nonempty_text(ref, "evidence reference")

    mismatches = []
    hypotheses = []
    for dimension, (field, code) in DIMENSIONS.items():
        expected = (expected_manifest.get("expected_output_digest")
                    if dimension == "output" else expected_manifest.get(field))
        observed = (observed_run.get("output_digest")
                    if dimension == "output" else observed_run.get(field))
        if expected is not None and observed != expected:
            item = {"dimension": dimension, "code": code,
                    "expected": expected, "observed": observed,
                    "evidence_refs": [observed_run.get("run_id", "unidentified-run")]}
            mismatches.append(item)
            hypotheses.append({
                "hypothesis_id": "H-" + code,
                "candidate_cause": {
                    "code": "executed code differs from preregistered code",
                    "data": "executed dataset differs from preregistered dataset",
                    "environment": "execution environment differs from preregistered environment",
                    "output": "observed output differs from expected output",
                }[dimension],
                "dimension": dimension, "supporting_evidence": [item],
                "confidence": "UNRANKED",
                "discriminating_test": "Run a controlled comparison that changes only the "
                    + dimension + " dimension and records the effective input digest.",
            })
    for dimension in ("methodology", "measurement"):
        item = observations.get(dimension)
        if item:
            mismatches.append({"dimension": dimension,
                "code": dimension.upper() + "_REVIEW_REQUIRED",
                "description": _nonempty_text(item.get("description"), dimension + " description"),
                "evidence_refs": item.get("evidence_refs", [])})
            hypotheses.append({
                "hypothesis_id": "H-" + dimension.upper() + "-REVIEW",
                "candidate_cause": item["description"],
                "dimension": dimension, "supporting_evidence": item.get("evidence_refs", []),
                "confidence": "UNRANKED",
                "discriminating_test": "Pre-register and independently review a controlled "
                    + dimension + " comparison.",
            })

    status = observed_run["status"]
    if status == "REPRODUCED" and not mismatches:
        disposition = "NO_RECORDED_DISCREPANCY"
    elif status == "INCONCLUSIVE":
        disposition = "INSUFFICIENT_EXECUTION_EVIDENCE"
    else:
        disposition = "DISCREPANCY_REQUIRES_DIAGNOSIS" if mismatches else "FAILURE_UNCLASSIFIED"

    prior_state = prior_claim_state or {}
    if not isinstance(prior_state, dict):
        raise ReproductionError("prior_claim_state must be an object")
    prior_disposition = prior_state.get("disposition", "UNKNOWN")
    revalidation = {
        "recommended": bool(mismatches or status in {"FAILED", "INCONCLUSIVE"}),
        "trigger": "REPRODUCTION_DISCREPANCY" if mismatches or status != "REPRODUCED" else None,
        "affected_claim_id": expected_manifest["claim_id"],
        "prior_disposition": prior_disposition,
        "automatic_claim_invalidation": False,
        "reason": "A discrepancy is a revalidation signal, not proof that the prior claim is false.",
    }
    timestamp = analyzed_at or datetime.now(timezone.utc)
    if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
        raise ReproductionError("analyzed_at must be timezone-aware")
    return {
        "schema": "imia.discrepancy-dossier/1.0",
        "experiment_id": expected_manifest["experiment_id"],
        "claim_id": expected_manifest["claim_id"],
        "reproduction_run_id": observed_run.get("run_id"),
        "analyzed_at": timestamp.astimezone(timezone.utc).isoformat(),
        "reproduction_status": status,
        "disposition": disposition,
        "mismatches": mismatches,
        "competing_hypotheses": hypotheses,
        "diagnostic_experiments": [h["discriminating_test"] for h in hypotheses],
        "revalidation": revalidation,
        "epistemic_limits": [
            "Classification is based only on supplied digests and observations.",
            "Hypotheses are candidates, not causal findings; confidence is intentionally unranked.",
            "A proposed diagnostic test is not an executed experiment.",
            "No prior scientific claim is automatically invalidated.",
            "A matching digest does not independently attest what a runner actually executed.",
        ],
    }
