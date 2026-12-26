#!/usr/bin/env python3
"""Verify the downloaded official Clay PDF artifact against IMIA's source register."""
from __future__ import annotations
import argparse, hashlib, json, re, sys
from pathlib import Path

MANIFEST_REL = Path("research/millennium/official_pdf_ingestion_manifest.json")
REGISTER_REL = Path("research/paper1/official-source-register.json")
PDF_ROOT = Path("artifacts/millennium/sha256")
HEX64 = re.compile(r"^[a-f0-9]{64}$")

class VerificationError(Exception):
    pass

def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise VerificationError(f"cannot load {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise VerificationError(f"{path} must contain a JSON object")
    return value

def verify_bundle(root: Path) -> list[dict]:
    manifest = load_json(root / MANIFEST_REL)
    register = load_json(root / REGISTER_REL)
    if manifest.get("schema") != "imia.millennium.official-pdf-ingestion.v1":
        raise VerificationError("unsupported ingestion manifest schema")
    if manifest.get("source_authority") != "Clay Mathematics Institute":
        raise VerificationError("unexpected source authority")
    problems, records = register.get("problems"), manifest.get("records")
    if not isinstance(problems, dict) or not isinstance(records, list):
        raise VerificationError("source register problems or manifest records missing")
    if manifest.get("record_count") != 6 or len(records) != 6:
        raise VerificationError("exactly six manifest records are required")
    if len({r.get("problem_id") for r in records if isinstance(r, dict)}) != 6:
        raise VerificationError("manifest problem IDs must be six unique records")
    seen, verified = set(), []
    for record in records:
        if not isinstance(record, dict):
            raise VerificationError("manifest record must be an object")
        problem_id = record.get("problem_id")
        if problem_id not in problems or problem_id in seen:
            raise VerificationError(f"unknown or duplicate problem_id: {problem_id}")
        seen.add(problem_id)
        source = problems[problem_id]
        artifact, transport = record.get("artifact") or {}, record.get("transport") or {}
        integrity = record.get("integrity_verification") or {}
        url, digest = source.get("url"), artifact.get("sha256")
        if transport.get("final_url") != url or artifact.get("source_url") != url:
            raise VerificationError(f"{problem_id}: final/source URL differs from source register")
        if not isinstance(digest, str) or not HEX64.fullmatch(digest):
            raise VerificationError(f"{problem_id}: malformed SHA-256")
        if artifact.get("storage_uri") != f"sha256:{digest}":
            raise VerificationError(f"{problem_id}: storage URI is not content-addressed")
        expected_rel = PDF_ROOT / digest[:2] / digest
        if artifact.get("storage_path") != expected_rel.as_posix():
            raise VerificationError(f"{problem_id}: storage path does not match digest")
        if integrity.get("valid") is not True:
            raise VerificationError(f"{problem_id}: ingestion integrity flag is not true")
        if integrity.get("expected_sha256") != digest or integrity.get("actual_sha256") != digest:
            raise VerificationError(f"{problem_id}: manifest hash fields disagree")
        byte_count = artifact.get("byte_count")
        if not isinstance(byte_count, int) or byte_count <= 0:
            raise VerificationError(f"{problem_id}: invalid byte_count")
        if integrity.get("expected_byte_count") != byte_count or integrity.get("actual_byte_count") != byte_count:
            raise VerificationError(f"{problem_id}: manifest byte counts disagree")
        pdf_path = root / expected_rel
        if pdf_path.is_symlink() or not pdf_path.is_file():
            raise VerificationError(f"{problem_id}: missing or unsafe PDF bytes at {expected_rel}")
        data = pdf_path.read_bytes()
        if len(data) != byte_count:
            raise VerificationError(f"{problem_id}: actual byte count mismatch")
        actual_hash = hashlib.sha256(data).hexdigest()
        if actual_hash != digest:
            raise VerificationError(f"{problem_id}: actual PDF SHA-256 mismatch")
        if not data.startswith(b"%PDF-"):
            raise VerificationError(f"{problem_id}: stored artifact does not have a PDF signature")
        verified.append({"problem_id": problem_id, "sha256": actual_hash,
                         "byte_count": len(data), "path": expected_rel.as_posix()})
    if seen != set(problems):
        raise VerificationError(f"source register problems missing from manifest: {sorted(set(problems)-seen)}")
    return sorted(verified, key=lambda item: item["problem_id"])

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    try:
        records = verify_bundle(args.root.resolve())
    except VerificationError as exc:
        print(f"ARTIFACT_BUNDLE: FAIL: {exc}", file=sys.stderr)
        return 2
    print("ARTIFACT_BUNDLE: PASS")
    print(f"VERIFIED_PDF_COUNT: {len(records)}")
    print("ASSURANCE_SCOPE: SOURCE_REGISTER_BINDING_AND_BYTE_INTEGRITY_ONLY")
    print("TRANSCRIPTION_ACCURACY: NOT_ASSESSED")
    print("MATHEMATICAL_VALIDITY: NOT_ASSESSED")
    print("PROOF_VALIDITY: NOT_ASSESSED")
    print("HUMAN_REVIEW: NOT_ASSESSED")
    for item in records:
        print(f"{item['problem_id']} {item['byte_count']} {item['sha256']}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
