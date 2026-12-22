"""Research reproducibility registry and external validation assessment.

Records exact experiment bindings, declared execution environments, output
artifacts, independent rerun reports, and external review decisions. This module
does not execute experiments, inspect artifact bytes, authenticate identities,
or establish mathematical truth.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from typing import Iterable

RUN_OUTCOMES = frozenset({"SUCCESS", "FAILED", "INCONCLUSIVE"})
REVIEW_DECISIONS = frozenset({"SUPPORTS", "CONTRADICTS", "INCONCLUSIVE"})
REPRO_STATES = frozenset({"NOT_REPRODUCED", "REPRODUCED", "DIVERGENT", "INCONCLUSIVE", "BLOCKED"})
ZERO = "0" * 64


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class ExperimentManifest:
    manifest_id: str
    task_id: str
    campaign_id: str
    problem_id: str
    candidate_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    input_manifest_sha256: str
    code_revision: str
    environment_sha256: str
    toolchain_sha256: str
    dependency_lock_sha256: str
    configuration_sha256: str
    random_seed: int
    comparison_mode: str
    numeric_tolerance: float
    resource_limit: str
    manifest_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "manifest_sha256"}

    def validate(self):
        for name in ("manifest_id", "task_id", "campaign_id", "problem_id",
                     "candidate_id", "statement_id", "code_revision", "resource_limit"):
            _required(getattr(self, name), name)
        if isinstance(self.statement_version, bool) or not isinstance(self.statement_version, int) or self.statement_version < 1:
            raise ValueError("statement_version must be positive")
        for name in ("statement_sha256", "source_sha256", "input_manifest_sha256",
                     "environment_sha256", "toolchain_sha256", "dependency_lock_sha256",
                     "configuration_sha256"):
            _sha(getattr(self, name), name)
        if isinstance(self.random_seed, bool) or not isinstance(self.random_seed, int):
            raise ValueError("random_seed must be an integer")
        if self.comparison_mode not in {"EXACT", "NUMERIC_TOLERANCE"}:
            raise ValueError("unsupported comparison mode")
        if isinstance(self.numeric_tolerance, bool) or not isinstance(self.numeric_tolerance, (int, float)) or not math.isfinite(self.numeric_tolerance) or self.numeric_tolerance < 0:
            raise ValueError("numeric_tolerance must be finite and non-negative")
        if self.comparison_mode == "EXACT" and self.numeric_tolerance != 0:
            raise ValueError("EXACT comparison requires zero tolerance")
        if self.manifest_sha256 != _digest(self.payload()):
            raise ValueError("manifest digest mismatch")


@dataclass(frozen=True)
class ArtifactRecord:
    artifact_id: str
    media_type: str
    byte_size: int
    sha256: str

    def validate(self):
        _required(self.artifact_id, "artifact_id")
        _required(self.media_type, "media_type")
        if isinstance(self.byte_size, bool) or not isinstance(self.byte_size, int) or self.byte_size < 0:
            raise ValueError("artifact byte_size must be non-negative")
        _sha(self.sha256, "artifact sha256")


@dataclass(frozen=True)
class ExperimentRun:
    run_id: str
    manifest_id: str
    manifest_sha256: str
    executor_id: str
    environment_sha256: str
    outcome: str
    artifacts: tuple[ArtifactRecord, ...]
    metrics: tuple[tuple[str, float], ...]
    log_sha256: str
    run_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "run_sha256"}

    def validate(self):
        for name in ("run_id", "manifest_id", "executor_id"):
            _required(getattr(self, name), name)
        _sha(self.manifest_sha256, "manifest_sha256")
        _sha(self.environment_sha256, "environment_sha256")
        _sha(self.log_sha256, "log_sha256")
        if self.outcome not in RUN_OUTCOMES:
            raise ValueError("unsupported run outcome")
        if len({x.artifact_id for x in self.artifacts}) != len(self.artifacts):
            raise ValueError("duplicate artifact IDs")
        for item in self.artifacts:
            item.validate()
        if len({x[0] for x in self.metrics}) != len(self.metrics):
            raise ValueError("duplicate metric names")
        for name, value in self.metrics:
            _required(name, "metric name")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("metrics must be finite numbers")
        if self.run_sha256 != _digest(self.payload()):
            raise ValueError("run digest mismatch")


@dataclass(frozen=True)
class ExternalValidation:
    review_id: str
    manifest_id: str
    manifest_sha256: str
    run_ids: tuple[str, ...]
    reviewer_id: str
    organization: str
    scope: str
    decision: str
    findings: tuple[str, ...]
    evidence_sha256: str
    review_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "review_sha256"}

    def validate(self):
        for name in ("review_id", "manifest_id", "reviewer_id", "organization", "scope"):
            _required(getattr(self, name), name)
        _sha(self.manifest_sha256, "manifest_sha256")
        _sha(self.evidence_sha256, "evidence_sha256")
        if self.decision not in REVIEW_DECISIONS:
            raise ValueError("unsupported review decision")
        if len(set(self.run_ids)) != len(self.run_ids) or not self.run_ids:
            raise ValueError("review requires unique run IDs")
        if self.decision == "SUPPORTS" and self.findings:
            raise ValueError("SUPPORTS review cannot contain unresolved findings")
        if self.decision != "SUPPORTS" and not self.findings:
            raise ValueError("non-supporting review requires findings")
        if self.review_sha256 != _digest(self.payload()):
            raise ValueError("review digest mismatch")


@dataclass(frozen=True)
class ReproducibilityRegistry:
    registry_id: str
    manifests: tuple[ExperimentManifest, ...]
    runs: tuple[ExperimentRun, ...]
    reviews: tuple[ExternalValidation, ...]
    registry_sha256: str


@dataclass(frozen=True)
class ReproducibilityAssessment:
    manifest_id: str
    state: str
    original_run_id: str
    independent_run_ids: tuple[str, ...]
    matching_run_ids: tuple[str, ...]
    divergent_run_ids: tuple[str, ...]
    blocked_run_ids: tuple[str, ...]
    reasons: tuple[str, ...]
    review_ids: tuple[str, ...]
    review_decisions: tuple[str, ...]
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    assessment_sha256: str


def _registry_digest(registry_id, manifests, runs, reviews):
    return _digest({"registry_id": registry_id,
                    "manifests": [asdict(x) for x in manifests],
                    "runs": [asdict(x) for x in runs],
                    "reviews": [asdict(x) for x in reviews]})


def create_registry(registry_id):
    _required(registry_id, "registry_id")
    return ReproducibilityRegistry(registry_id, (), (), (),
                                   _registry_digest(registry_id, (), (), ()))


def validate_registry(registry):
    if not isinstance(registry, ReproducibilityRegistry):
        raise ValueError("ReproducibilityRegistry required")
    _required(registry.registry_id, "registry_id")
    manifests = {x.manifest_id: x for x in registry.manifests}
    if len(manifests) != len(registry.manifests):
        raise ValueError("duplicate manifest ID")
    for item in registry.manifests:
        item.validate()
    runs = {x.run_id: x for x in registry.runs}
    if len(runs) != len(registry.runs):
        raise ValueError("duplicate run ID")
    for item in registry.runs:
        item.validate()
        manifest = manifests.get(item.manifest_id)
        if manifest is None or item.manifest_sha256 != manifest.manifest_sha256:
            raise ValueError("run has missing or stale manifest binding")
    reviews = {x.review_id: x for x in registry.reviews}
    if len(reviews) != len(registry.reviews):
        raise ValueError("duplicate review ID")
    for item in registry.reviews:
        item.validate()
        manifest = manifests.get(item.manifest_id)
        if manifest is None or item.manifest_sha256 != manifest.manifest_sha256:
            raise ValueError("review has missing or stale manifest binding")
        if any(run_id not in runs or runs[run_id].manifest_id != item.manifest_id for run_id in item.run_ids):
            raise ValueError("review references missing or mismatched runs")
    if registry.registry_sha256 != _registry_digest(registry.registry_id,
            registry.manifests, registry.runs, registry.reviews):
        raise ValueError("registry digest mismatch")


def _replace(registry, manifests=None, runs=None, reviews=None):
    values = (registry.manifests if manifests is None else tuple(manifests),
              registry.runs if runs is None else tuple(runs),
              registry.reviews if reviews is None else tuple(reviews))
    result = ReproducibilityRegistry(registry.registry_id, *values,
                                     _registry_digest(registry.registry_id, *values))
    validate_registry(result)
    return result


def register_manifest(registry, *, manifest_id, task_id, campaign_id, problem_id,
                      candidate_id, statement_id, statement_version,
                      statement_sha256, source_sha256, input_manifest_sha256,
                      code_revision, environment_sha256, toolchain_sha256,
                      dependency_lock_sha256, configuration_sha256, random_seed,
                      comparison_mode="EXACT", numeric_tolerance=0.0,
                      resource_limit="UNSPECIFIED"):
    validate_registry(registry)
    if any(x.manifest_id == manifest_id for x in registry.manifests):
        raise ValueError("duplicate manifest ID")
    item = ExperimentManifest(manifest_id, task_id, campaign_id, problem_id,
        candidate_id, statement_id, statement_version, statement_sha256,
        source_sha256, input_manifest_sha256, code_revision, environment_sha256,
        toolchain_sha256, dependency_lock_sha256, configuration_sha256,
        random_seed, comparison_mode, numeric_tolerance, resource_limit, "")
    manifest = ExperimentManifest(**{**item.payload(),
                                      "manifest_sha256": _digest(item.payload())})
    manifest.validate()
    return _replace(registry, manifests=registry.manifests + (manifest,))


def record_run(registry, *, run_id, manifest_id, executor_id, environment_sha256,
               outcome, artifacts=(), metrics=(), log_sha256):
    validate_registry(registry)
    if any(x.run_id == run_id for x in registry.runs):
        raise ValueError("duplicate run ID")
    manifests = {x.manifest_id: x for x in registry.manifests}
    manifest = manifests.get(manifest_id)
    if manifest is None:
        raise ValueError("unknown manifest")
    item = ExperimentRun(run_id, manifest_id, manifest.manifest_sha256,
        executor_id, environment_sha256, outcome, tuple(artifacts),
        tuple(sorted((str(k), float(v)) for k, v in dict(metrics).items())),
        log_sha256, "")
    run = ExperimentRun(**{**item.payload(), "run_sha256": _digest(item.payload())})
    run.validate()
    return _replace(registry, runs=registry.runs + (run,))


def record_external_validation(registry, *, review_id, manifest_id, run_ids,
                               reviewer_id, organization, scope, decision,
                               findings=(), evidence_sha256):
    validate_registry(registry)
    if any(x.review_id == review_id for x in registry.reviews):
        raise ValueError("duplicate review ID")
    manifests = {x.manifest_id: x for x in registry.manifests}
    manifest = manifests.get(manifest_id)
    if manifest is None:
        raise ValueError("unknown manifest")
    item = ExternalValidation(review_id, manifest_id, manifest.manifest_sha256,
        tuple(run_ids), reviewer_id, organization, scope, decision,
        tuple(findings), evidence_sha256, "")
    review = ExternalValidation(**{**item.payload(),
                                    "review_sha256": _digest(item.payload())})
    review.validate()
    return _replace(registry, reviews=registry.reviews + (review,))


def _outputs_match(manifest, original, rerun):
    if original.outcome != "SUCCESS" or rerun.outcome != "SUCCESS":
        return False, "RUN_OUTCOME_NOT_SUCCESS"
    if original.environment_sha256 != manifest.environment_sha256 or rerun.environment_sha256 != manifest.environment_sha256:
        return False, "ENVIRONMENT_DIGEST_MISMATCH"
    if original.artifacts != rerun.artifacts:
        return False, "ARTIFACT_INVENTORY_MISMATCH"
    left, right = dict(original.metrics), dict(rerun.metrics)
    if set(left) != set(right):
        return False, "METRIC_SET_MISMATCH"
    if manifest.comparison_mode == "EXACT":
        if left != right:
            return False, "METRIC_VALUE_MISMATCH"
    elif any(abs(left[key] - right[key]) > manifest.numeric_tolerance for key in left):
        return False, "METRIC_OUTSIDE_TOLERANCE"
    return True, ""


def assess_reproducibility(registry, manifest_id, original_run_id):
    validate_registry(registry)
    manifests = {x.manifest_id: x for x in registry.manifests}
    runs = {x.run_id: x for x in registry.runs}
    manifest = manifests.get(manifest_id)
    original = runs.get(original_run_id)
    if manifest is None or original is None or original.manifest_id != manifest_id:
        raise ValueError("original run must match a registered manifest")
    independent = sorted((x for x in registry.runs
                          if x.manifest_id == manifest_id and x.run_id != original_run_id),
                         key=lambda x: x.run_id)
    matching, divergent, blocked, reasons = [], [], [], []
    for run in independent:
        if run.executor_id == original.executor_id:
            blocked.append(run.run_id)
            reasons.append(run.run_id + ":EXECUTOR_NOT_DISTINCT")
            continue
        matches, reason = _outputs_match(manifest, original, run)
        if matches:
            matching.append(run.run_id)
        elif reason == "RUN_OUTCOME_NOT_SUCCESS":
            blocked.append(run.run_id)
            reasons.append(run.run_id + ":" + reason)
        else:
            divergent.append(run.run_id)
            reasons.append(run.run_id + ":" + reason)
    if original.outcome != "SUCCESS":
        state = "INCONCLUSIVE"
    elif matching:
        state = "REPRODUCED"
    elif divergent:
        state = "DIVERGENT"
    elif blocked:
        state = "BLOCKED"
    else:
        state = "NOT_REPRODUCED"
    reviews = sorted((x for x in registry.reviews
                      if x.manifest_id == manifest_id
                      and set(x.run_ids).issubset({original_run_id} | set(matching))),
                     key=lambda x: x.review_id)
    provisional = ReproducibilityAssessment(
        manifest_id, state, original_run_id, tuple(x.run_id for x in independent),
        tuple(matching), tuple(divergent), tuple(blocked), tuple(reasons),
        tuple(x.review_id for x in reviews), tuple(x.decision for x in reviews),
        "NOT_VERIFIED", "NOT_ASSESSED", False, "")
    return ReproducibilityAssessment(**{**asdict(provisional),
                                        "assessment_sha256": _digest(provisional.__dict__)})


def validate_assessment(assessment):
    if not isinstance(assessment, ReproducibilityAssessment):
        raise ValueError("ReproducibilityAssessment required")
    if assessment.state not in REPRO_STATES:
        raise ValueError("unsupported reproducibility state")
    if (assessment.proof_validity != "NOT_VERIFIED" or
        assessment.theorem_resolution != "NOT_ASSESSED" or assessment.claim_state_mutated):
        raise ValueError("reproducibility cannot establish or mutate proof state")
    payload = {**asdict(assessment), "assessment_sha256": ""}
    if _digest(payload) != assessment.assessment_sha256:
        raise ValueError("assessment digest mismatch")
