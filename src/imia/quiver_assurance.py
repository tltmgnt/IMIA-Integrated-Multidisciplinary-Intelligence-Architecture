"""Claim-scoped assurance dossier for bounded Nakajima Jordan-quiver evidence."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

SCHEMA_VERSION = "imia.quiver-assurance-dossier.v1"
SUPPORTED_BENCHMARKS = tuple(f"B{i}" for i in range(11))
_REQUIRED_SCOPE = ("quiver_type", "base_field", "coefficient_domain", "dimension_vectors", "stability_convention", "moment_map_convention")

def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise ValueError("dossier evidence must be finite JSON-compatible data") from error

def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()

def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{name} must be a mapping")
    return value

def _string(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value

def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value

def _scope(value: Mapping[str, Any]) -> dict[str, Any]:
    result = dict(value)
    for field in _REQUIRED_SCOPE:
        if field not in result:
            raise ValueError(f"scope is missing required field: {field}")
        if field != "dimension_vectors":
            _string(result[field], f"scope.{field}")
    dimensions = result["dimension_vectors"]
    if not isinstance(dimensions, Sequence) or isinstance(dimensions, (str, bytes)) or not dimensions:
        raise TypeError("scope.dimension_vectors must be a non-empty sequence")
    for index, vector in enumerate(dimensions):
        if not isinstance(vector, Mapping) or not vector:
            raise ValueError(f"scope.dimension_vectors[{index}] must be a non-empty mapping")
        for key, dimension in vector.items():
            _string(key, "dimension key")
            _positive_int(dimension, f"scope.dimension_vectors[{index}].{key}")
    return result

def _run(value: Any, expected_commit: str) -> dict[str, Any]:
    item = dict(_mapping(value, "benchmark run"))
    benchmark = _string(item.get("benchmark_id"), "benchmark_id")
    if benchmark not in SUPPORTED_BENCHMARKS:
        raise ValueError(f"unsupported benchmark_id: {benchmark}")
    for field in ("implementation", "implementation_version", "exact_domain", "source_commit", "result_digest"):
        _string(item.get(field), f"{benchmark}.{field}")
    seeds = item.get("seeds")
    if not isinstance(seeds, Sequence) or isinstance(seeds, (str, bytes)) or any(isinstance(seed, bool) or not isinstance(seed, (int, str)) for seed in seeds):
        raise TypeError(f"{benchmark}.seeds must be a sequence of integers or strings")
    _positive_int(item.get("fixture_count"), f"{benchmark}.fixture_count")
    checks = _mapping(item.get("checks"), f"{benchmark}.checks")
    for field in ("moment_map", "stability", "gauge_covariance", "gauge_invariance"):
        if checks.get(field) is not True:
            raise ValueError(f"{benchmark}.checks.{field} must be exactly true")
    ci = _mapping(item.get("software_validation"), f"{benchmark}.software_validation")
    passed = ci.get("status") == "passed" and ci.get("commit_sha") == expected_commit
    item["software_gate"] = {"status": "passed" if passed else "blocked", "reported_status": ci.get("status"), "reported_commit": ci.get("commit_sha"), "expected_commit": expected_commit}
    return item

def build_quiver_assurance_dossier(*, claim_id: str, claim_statement: str, expected_commit: str, scope: Mapping[str, Any], benchmark_runs: Sequence[Mapping[str, Any]], reference_implementations: Sequence[Mapping[str, Any]], reproducibility: Mapping[str, Any], independent_review: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Consolidate caller-supplied evidence; does not authenticate sources or prove theorems."""
    _string(claim_id, "claim_id")
    _string(claim_statement, "claim_statement")
    _string(expected_commit, "expected_commit")
    normalized_scope = _scope(_mapping(scope, "scope"))
    if not isinstance(benchmark_runs, Sequence) or isinstance(benchmark_runs, (str, bytes)) or not benchmark_runs:
        raise ValueError("benchmark_runs must be a non-empty sequence")
    runs = [_run(run, expected_commit) for run in benchmark_runs]
    ids = [run["benchmark_id"] for run in runs]
    if len(ids) != len(set(ids)):
        raise ValueError("benchmark_ids must be unique")
    runs.sort(key=lambda run: run["benchmark_id"])
    if not isinstance(reference_implementations, Sequence) or isinstance(reference_implementations, (str, bytes)):
        raise TypeError("reference_implementations must be a sequence")
    references = []
    for index, reference in enumerate(reference_implementations):
        item = dict(_mapping(reference, f"reference_implementations[{index}]"))
        for field in ("name", "version", "arithmetic", "source_digest"):
            _string(item.get(field), f"reference_implementations[{index}].{field}")
        if not isinstance(item.get("independent_of"), Sequence) or isinstance(item.get("independent_of"), (str, bytes)):
            raise TypeError(f"reference_implementations[{index}].independent_of must be a sequence")
        references.append(item)
    references.sort(key=lambda item: (item["name"], item["version"]))
    repro = dict(_mapping(reproducibility, "reproducibility"))
    for field in ("seed_manifest_digest", "fixture_manifest_digest", "replay_digest"):
        _string(repro.get(field), f"reproducibility.{field}")
    repro["status"] = "passed" if repro.get("replay_matches") is True and repro.get("seed_manifest_digest") == repro.get("replayed_seed_manifest_digest") and repro.get("fixture_manifest_digest") == repro.get("replayed_fixture_manifest_digest") else "blocked"
    software_passed = all(run["software_gate"]["status"] == "passed" for run in runs)
    independent = len(references) >= 2 and any(reference["independent_of"] for reference in references)
    review = dict(independent_review or {})
    review_passed = review.get("status") == "verified" and review.get("reviewed_commit") == expected_commit and bool(review.get("reviewer")) and bool(review.get("review_report_digest"))
    gates = {
        "software_validation": "passed" if software_passed else "blocked",
        "reproducibility": repro["status"],
        "reference_implementation_inventory": "passed" if independent else "blocked",
        "independent_mathematical_review": "passed" if review_passed else "blocked",
    }
    obligations = [name for name, status in gates.items() if status != "passed"]
    payload = {
        "schema": SCHEMA_VERSION,
        "claim": {"id": claim_id, "statement": claim_statement},
        "reviewed_commit": expected_commit,
        "scope": normalized_scope,
        "benchmark_runs": runs,
        "reference_implementations": references,
        "reproducibility": repro,
        "independent_review": review,
        "gates": gates,
        "claim_state": "SUPPORTED_WITHIN_DECLARED_FINITE_SCOPE" if not obligations else "BLOCKED",
        "unresolved_obligations": obligations,
        "theorem_boundary": {"finite_computational_evidence_only": True, "global_geometry_proved": False, "quotient_construction_proved": False, "smoothness_proved": False, "theorem_claim_requires_separate_proof_artifact": True},
    }
    payload["evidence_fingerprint"] = _digest(payload)
    return payload

def verify_dossier_fingerprint(dossier: Mapping[str, Any]) -> bool:
    """Verify canonical content integrity, not provenance or authenticity."""
    item = dict(_mapping(dossier, "dossier"))
    fingerprint = item.pop("evidence_fingerprint", None)
    return isinstance(fingerprint, str) and len(fingerprint) == 64 and fingerprint == _digest(item)
