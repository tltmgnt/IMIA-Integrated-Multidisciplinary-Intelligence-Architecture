"""M55: local artifact identity and reproduction evidence gate.

Records are data, not authenticated attestations. The caller must authenticate
identities and approve evidence independently before using this gate.
"""
from dataclasses import dataclass
import hashlib
import json


def digest(data):
    """Hash exact bytes, not a mutable filename."""
    if not isinstance(data, bytes):
        raise TypeError("artifact must be bytes")
    return hashlib.sha256(data).hexdigest()


def manifest_id(manifest):
    """Hash canonical JSON for a manifest with string keys and JSON values."""
    return digest(json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8"))


@dataclass(frozen=True)
class Run:
    manifest: str
    verifier: str
    version: str
    operator: str
    environment: str
    result: str
    output: str


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str


def assess(manifest, runs, revoked=()):
    """Evaluate supplied records; identity and execution authenticity are external.

    Manifest requires claim, scope, input_digest and expected_output_digest.
    Revoked entries are manifest IDs or output digests.
    """
    required = ("claim", "scope", "input_digest", "expected_output_digest")
    if not isinstance(manifest, dict) or not all(
            isinstance(manifest.get(k), str) and manifest[k].strip() for k in required):
        return Decision("BLOCKED", "missing manifest fields")
    try:
        mid = manifest_id(manifest)
    except (TypeError, ValueError):
        return Decision("BLOCKED", "invalid manifest")
    if mid in revoked or manifest["expected_output_digest"] in revoked or manifest["input_digest"] in revoked:
        return Decision("REVOKED", "manifest or artifact revoked")
    if not isinstance(runs, (list, tuple)) or not all(isinstance(r, Run) for r in runs):
        return Decision("BLOCKED", "invalid run records")
    if any(r.manifest != mid for r in runs):
        return Decision("BLOCKED", "manifest mismatch")
    if any(r.output in revoked for r in runs):
        return Decision("REVOKED", "run output revoked")
    if any(not all(isinstance(v, str) and v.strip() for v in
                   (r.verifier, r.version, r.operator, r.environment, r.result, r.output))
           for r in runs):
        return Decision("BLOCKED", "missing run metadata")
    if any(r.result != "PASS" or r.output != manifest["expected_output_digest"] for r in runs):
        return Decision("BLOCKED", "failed or conflicting execution")
    if len({r.operator for r in runs}) < 2 or len({r.verifier for r in runs}) < 2:
        return Decision("PENDING", "distinct operators and verifiers required")
    # Require a pair with both distinct operators and distinct verifier identities.
    if not any(a.operator != b.operator and a.verifier != b.verifier
               for a in runs for b in runs):
        return Decision("PENDING", "no independent candidate pair")
    return Decision("CANDIDATE_REPRODUCTION", "external authentication and review required")
