#!/usr/bin/env python3
"""Verify a signed append-only registry of TIC held-out test evaluations.

This checks uniqueness only within the supplied snapshot. Global atomic
uniqueness requires a centralized transactional service and immutable storage.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, sys
from pathlib import Path
try:
    import jsonschema
except ImportError as exc:
    raise SystemExit("Install with: pip install -e '.[annotation-test]'") from exc
ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "tic_test_evaluation_registry.schema.json"

class RegistryError(ValueError):
    """Invalid signed registry."""

def canonical_json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")

def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()

def entry_digest(entry):
    return sha256_bytes(canonical_json_bytes(entry))

def sign_registry_entry(entry, private_key):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private key must be Ed25519")
    payload = {k: v for k, v in entry.items() if k != "signature"}
    return {**payload, "signature": base64.b64encode(private_key.sign(canonical_json_bytes(payload))).decode("ascii")}

def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RegistryError(f"cannot read JSON {path}: {exc}") from exc

def _verify(entry, public_key):
    from cryptography.exceptions import InvalidSignature
    payload = {k: v for k, v in entry.items() if k != "signature"}
    try:
        public_key.verify(base64.b64decode(entry["signature"], validate=True), canonical_json_bytes(payload))
    except (ValueError, TypeError, InvalidSignature) as exc:
        raise RegistryError("registry entry signature verification failed") from exc

def validate_evaluation_registry(registry_path, trusted_public_key_path, ledger_directory):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    raw = Path(registry_path).read_bytes()
    registry = _json(registry_path)
    errors = list(jsonschema.Draft202012Validator(_json(SCHEMA), format_checker=jsonschema.FormatChecker()).iter_errors(registry))
    if errors:
        raise RegistryError("registry schema validation failed: " + "; ".join(e.message for e in errors))
    try:
        key = serialization.load_pem_public_key(Path(trusted_public_key_path).read_bytes())
    except (OSError, ValueError, TypeError) as exc:
        raise RegistryError(f"cannot load trusted public key: {exc}") from exc
    if not isinstance(key, Ed25519PublicKey):
        raise RegistryError("trusted public key must be Ed25519")
    seen_splits, seen_ledgers, previous = set(), set(), None
    ledger_dir = Path(ledger_directory)
    for seq, entry in enumerate(registry["entries"], 1):
        if entry["sequence"] != seq:
            raise RegistryError("registry sequence must be contiguous starting at 1")
        if entry["previous_entry_sha256"] != previous:
            raise RegistryError("registry hash chain is broken")
        if entry["split_id"] in seen_splits:
            raise RegistryError(f"duplicate test split registration: {entry['split_id']}")
        if entry["ledger_id"] in seen_ledgers:
            raise RegistryError(f"duplicate ledger ID: {entry['ledger_id']}")
        _verify(entry, key)
        ledger_path = ledger_dir / (entry["ledger_id"] + ".json")
        try:
            ledger_raw = ledger_path.read_bytes()
        except OSError as exc:
            raise RegistryError(f"cannot read registered ledger {entry['ledger_id']}: {exc}") from exc
        if sha256_bytes(ledger_raw) != entry["ledger_sha256"]:
            raise RegistryError(f"registered ledger digest mismatch: {entry['ledger_id']}")
        ledger = _json(ledger_path)
        if ledger.get("ledger_id") != entry["ledger_id"] or ledger.get("split_id") != entry["split_id"]:
            raise RegistryError(f"registered ledger identity mismatch: {entry['ledger_id']}")
        seen_splits.add(entry["split_id"])
        seen_ledgers.add(entry["ledger_id"])
        previous = entry_digest(entry)
    return {
        "report_metric":"imia_tic_evaluation_registry_v1",
        "validation_status":"valid","registry_id":registry["registry_id"],
        "entry_count":len(registry["entries"]),
        "registered_split_count":len(seen_splits),
        "registered_ledger_count":len(seen_ledgers),
        "registry_sha256":sha256_bytes(raw),"last_entry_sha256":previous,
        "trusted_public_key_sha256":sha256_bytes(Path(trusted_public_key_path).read_bytes()),
        "global_uniqueness_enforced":False,
        "limitations":[
            "Only the supplied registry snapshot is checked; forks or omitted histories are not detectable.",
            "No atomic compare-and-append, concurrency control, or access control is provided.",
            "Global uniqueness requires a centralized transactional store with a unique constraint on frozen split ID."
        ]
    }

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry",required=True,type=Path)
    p.add_argument("--trusted-public-key",required=True,type=Path)
    p.add_argument("--ledger-directory",required=True,type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args(argv)
    try:
        result=validate_evaluation_registry(a.registry,a.trusted_public_key,a.ledger_directory)
    except (RegistryError,OSError,ValueError) as exc:
        print(f"tic evaluation registry: error: {exc}",file=sys.stderr)
        return 2
    rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if a.output: a.output.write_text(rendered,encoding="utf-8")
    else: sys.stdout.write(rendered)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
