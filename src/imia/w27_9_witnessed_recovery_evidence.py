"""W27.9 digest-bound witnessed recovery-rehearsal evidence bundles.

This module validates supplied evidence and Ed25519 witness signatures. It
cannot establish that an external retention provider, monotonic store, witness,
or operational rehearsal is genuine; those trust roots and observations remain
independently governed deployment responsibilities.
"""
from __future__ import annotations
import base64, hashlib, json, re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any
from cryptography.exceptions import InvalidSignature

BUNDLE_SCHEMA = "imia.w27-9-witnessed-recovery-evidence.v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")

class WitnessedRecoveryEvidenceError(ValueError):
    """Invalid or insufficient recovery-rehearsal evidence."""

def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise WitnessedRecoveryEvidenceError(f"non-canonical evidence: {exc}") from exc

def _digest(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise WitnessedRecoveryEvidenceError(f"{label} must be lowercase SHA-256")
    return value

def _instant(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise WitnessedRecoveryEvidenceError(f"{label} must be ISO-8601")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise WitnessedRecoveryEvidenceError(f"{label} is invalid") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise WitnessedRecoveryEvidenceError(f"{label} must include a timezone")
    return result

def _nonempty(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WitnessedRecoveryEvidenceError(f"{label} must be non-empty")
    return value.strip()

def _report_digest(report: Mapping[str, Any]) -> str:
    body = dict(report)
    claimed = body.pop("report_sha256", None)
    actual = hashlib.sha256(_canonical(body)).hexdigest()
    if claimed != actual:
        raise WitnessedRecoveryEvidenceError("W27.8 report digest is invalid")
    if report.get("schema") != "imia.w27-8-recovery-drill-report.v1":
        raise WitnessedRecoveryEvidenceError("unsupported recovery drill report")
    if report.get("passed") is not True:
        raise WitnessedRecoveryEvidenceError("only a passed W27.8 drill can be witnessed")
    return actual

def _witness_message(bundle_digest: str, witness_id: str, role: str, observed_at: str, administration_domain: str) -> bytes:
    return _canonical({"schema": BUNDLE_SCHEMA, "bundle_sha256": bundle_digest, "witness_id": witness_id,
        "role": role, "observed_at": observed_at, "administration_domain": administration_domain})

def create_witness_attestation(*, bundle_sha256: str, witness_id: str, role: str, observed_at: str,
                               administration_domain: str, signing_private_key: Any) -> dict[str, str]:
    """Sign a witness statement over the exact evidence-bundle digest."""
    digest = _digest(bundle_sha256, "bundle_sha256")
    wid, witness_role, domain = (_nonempty(witness_id, "witness_id"), _nonempty(role, "role"),
                                 _nonempty(administration_domain, "administration_domain"))
    _instant(observed_at, "observed_at")
    signature = signing_private_key.sign(_witness_message(digest, wid, witness_role, observed_at, domain))
    return {"witness_id": wid, "role": witness_role, "observed_at": observed_at,
            "administration_domain": domain, "signature": base64.b64encode(signature).decode("ascii")}

def build_witnessed_recovery_evidence(*, drill_report: Mapping[str, Any], retention_evidence: Mapping[str, Any],
        monotonic_evidence: Mapping[str, Any], witness_attestations: Sequence[Mapping[str, Any]],
        witness_public_keys: Mapping[str, Any], project_administration_domain: str,
        required_witnesses: int = 2) -> dict[str, Any]:
    """Validate supplied evidence and distinct witness signatures.

    Public keys and administration-domain labels are caller-supplied trust
    inputs. Successful validation is not proof of real-world independence.
    """
    if isinstance(required_witnesses, bool) or not isinstance(required_witnesses, int) or required_witnesses < 2:
        raise WitnessedRecoveryEvidenceError("required_witnesses must be an integer >= 2")
    if not isinstance(drill_report, Mapping):
        raise WitnessedRecoveryEvidenceError("drill_report must be a mapping")
    report_sha = _report_digest(drill_report)
    project_domain = _nonempty(project_administration_domain, "project_administration_domain")
    if not isinstance(retention_evidence, Mapping):
        raise WitnessedRecoveryEvidenceError("retention_evidence must be a mapping")
    retention = dict(retention_evidence)
    if retention.get("schema") != "imia.external-retention-evidence.v1":
        raise WitnessedRecoveryEvidenceError("unsupported retention evidence schema")
    archive_sha = _digest(retention.get("object_sha256"), "retention object_sha256")
    if archive_sha != _digest(drill_report.get("archive_sha256"), "drill archive_sha256"):
        raise WitnessedRecoveryEvidenceError("retained object digest does not match W27.8 archive")
    if retention.get("retention_mode") not in {"WORM", "OBJECT_LOCK_COMPLIANCE"}:
        raise WitnessedRecoveryEvidenceError("retention mode must provide declared immutable retention")
    for field in ("provider", "account_or_tenant", "object_locator", "evidence_reference"):
        _nonempty(retention.get(field), f"retention {field}")
    retention_domain = _nonempty(retention.get("administration_domain"), "retention administration_domain")
    if retention_domain == project_domain:
        raise WitnessedRecoveryEvidenceError("retention administration must differ from project administration")
    _instant(retention.get("retention_until"), "retention_until")
    _instant(retention.get("observed_at"), "retention observed_at")
    if not isinstance(monotonic_evidence, Mapping):
        raise WitnessedRecoveryEvidenceError("monotonic_evidence must be a mapping")
    monotonic = dict(monotonic_evidence)
    if monotonic.get("schema") != "imia.monotonic-high-water-evidence.v1":
        raise WitnessedRecoveryEvidenceError("unsupported monotonic evidence schema")
    sequence = monotonic.get("sequence")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < drill_report.get("observed_high_watermark", 0):
        raise WitnessedRecoveryEvidenceError("monotonic sequence is below the W27.8 observed high-water mark")
    _digest(monotonic.get("snapshot_sha256"), "monotonic snapshot_sha256")
    for field in ("source_id", "evidence_reference"):
        _nonempty(monotonic.get(field), f"monotonic {field}")
    monotonic_domain = _nonempty(monotonic.get("administration_domain"), "monotonic administration_domain")
    if monotonic_domain in {project_domain, retention_domain}:
        raise WitnessedRecoveryEvidenceError("monotonic source must have a distinct administration domain")
    _instant(monotonic.get("observed_at"), "monotonic observed_at")
    core = {"schema": BUNDLE_SCHEMA, "drill_report_sha256": report_sha, "retention_evidence": retention,
        "monotonic_evidence": monotonic, "project_administration_domain": project_domain,
        "limitations": {"external_claims_independently_authenticated": False, "trusted_time_established": False,
            "real_world_rehearsal_execution_proven": False, "witness_identity_established": False}}
    bundle_sha = hashlib.sha256(_canonical(core)).hexdigest()
    if isinstance(witness_attestations, (str, bytes)) or not isinstance(witness_attestations, Sequence):
        raise WitnessedRecoveryEvidenceError("witness_attestations must be a sequence")
    accepted, seen_ids = [], set()
    seen_domains = {project_domain, retention_domain, monotonic_domain}
    for item in witness_attestations:
        if not isinstance(item, Mapping):
            raise WitnessedRecoveryEvidenceError("each witness attestation must be a mapping")
        wid, role = _nonempty(item.get("witness_id"), "witness_id"), _nonempty(item.get("role"), "witness role")
        domain, observed_at = _nonempty(item.get("administration_domain"), "witness administration_domain"), _nonempty(item.get("observed_at"), "witness observed_at")
        _instant(observed_at, "witness observed_at")
        if wid in seen_ids:
            raise WitnessedRecoveryEvidenceError("duplicate witness identity")
        if domain in seen_domains:
            raise WitnessedRecoveryEvidenceError("witnesses and evidence sources require distinct administration domains")
        if role != "independent_observer":
            raise WitnessedRecoveryEvidenceError("witness role must be independent_observer")
        key = witness_public_keys.get(wid) if isinstance(witness_public_keys, Mapping) else None
        if key is None:
            raise WitnessedRecoveryEvidenceError(f"no trusted public key supplied for witness {wid}")
        try:
            signature = base64.b64decode(item.get("signature", ""), validate=True)
            key.verify(signature, _witness_message(bundle_sha, wid, role, observed_at, domain))
        except (ValueError, TypeError, InvalidSignature) as exc:
            raise WitnessedRecoveryEvidenceError(f"invalid witness signature for {wid}") from exc
        seen_ids.add(wid); seen_domains.add(domain)
        accepted.append({"witness_id": wid, "role": role, "observed_at": observed_at, "administration_domain": domain, "signature": base64.b64encode(signature).decode("ascii")})
    if len(accepted) < required_witnesses:
        raise WitnessedRecoveryEvidenceError("independent witness quorum not met")
    result = dict(core)
    result.update({"witnesses": sorted(accepted, key=lambda item: item["witness_id"]),
        "witness_quorum": required_witnesses, "signature_verification_passed": True,
        "evidence_completeness_passed": True, "real_world_rehearsal_execution_proven": False})
    result["bundle_sha256"] = hashlib.sha256(_canonical(result)).hexdigest()
    return result

def verify_witnessed_recovery_evidence(*, bundle: Mapping[str, Any],
        witness_public_keys: Mapping[str, Any]) -> dict[str, Any]:
    """Recompute the bundle digest and independently re-verify every signature."""
    if not isinstance(bundle, Mapping) or bundle.get("schema") != BUNDLE_SCHEMA:
        return {"valid": False, "errors": ["unsupported evidence bundle"], "real_world_rehearsal_execution_proven": False}
    supplied = dict(bundle); claimed = supplied.pop("bundle_sha256", None)
    actual = hashlib.sha256(_canonical(supplied)).hexdigest()
    errors = []
    if claimed != actual: errors.append("bundle digest mismatch")
    if bundle.get("evidence_completeness_passed") is not True: errors.append("evidence completeness not established")
    if bundle.get("real_world_rehearsal_execution_proven") is not False: errors.append("invalid operational-claim boundary")
    core = {key: bundle.get(key) for key in ("schema", "drill_report_sha256", "retention_evidence",
        "monotonic_evidence", "project_administration_domain", "limitations")}
    core_digest = hashlib.sha256(_canonical(core)).hexdigest()
    witnesses = bundle.get("witnesses")
    if not isinstance(witnesses, list) or len(witnesses) < bundle.get("witness_quorum", 2):
        errors.append("witness quorum missing")
    else:
        seen_ids, seen_domains = set(), {bundle.get("project_administration_domain"),
            bundle.get("retention_evidence", {}).get("administration_domain"),
            bundle.get("monotonic_evidence", {}).get("administration_domain")}
        for witness in witnesses:
            try:
                wid, role = _nonempty(witness.get("witness_id"), "witness_id"), witness.get("role")
                domain, observed_at = _nonempty(witness.get("administration_domain"), "administration_domain"), witness.get("observed_at")
                _instant(observed_at, "witness observed_at")
                if wid in seen_ids or domain in seen_domains or role != "independent_observer":
                    raise WitnessedRecoveryEvidenceError("duplicate or non-independent witness")
                key = witness_public_keys.get(wid)
                if key is None: raise WitnessedRecoveryEvidenceError("witness public key missing")
                signature = base64.b64decode(witness.get("signature", ""), validate=True)
                key.verify(signature, _witness_message(core_digest, wid, role, observed_at, domain))
                seen_ids.add(wid); seen_domains.add(domain)
            except (ValueError, TypeError, InvalidSignature, AttributeError) as exc:
                errors.append(f"witness signature/identity verification failed: {exc}")
    return {"valid": not errors, "errors": errors, "bundle_sha256": actual,
            "signature_verification_passed": not any("witness" in item for item in errors),
            "real_world_rehearsal_execution_proven": False}
