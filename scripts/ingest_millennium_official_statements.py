"""Download and ingest the six official Clay Millennium statement PDFs.

Network retrieval is deliberately separated from the local content-addressed
artifact store. Only the six hard-coded HTTPS Clay PDF URLs are accepted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from imia.millennium_artifact_store import ingest_artifact_file, verify_stored_artifact

OFFICIAL_STATEMENTS = {
    "riemann-hypothesis": "https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf",
    "navier-stokes": "https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf",
    "yang-mills-mass-gap": "https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf",
    "hodge-conjecture": "https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf",
    "birch-swinnerton-dyer": "https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf",
    "p-vs-np": "https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf",
}
MAX_PDF_BYTES = 30 * 1024 * 1024


def _download_official_pdf(url: str, destination: Path) -> dict[str, Any]:
    """Fetch one allowlisted Clay PDF and validate its transport and signature."""
    if url not in OFFICIAL_STATEMENTS.values():
        raise ValueError("URL is not in the official Clay statement allowlist")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "IMIA-Millennium-Artifact-Ingest/1.0", "Accept": "application/pdf"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        final_url = response.geturl()
        if not final_url.startswith("https://www.claymath.org/"):
            raise ValueError(f"unexpected redirect destination: {final_url}")
        payload = response.read(MAX_PDF_BYTES + 1)
        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        http_last_modified = response.headers.get("Last-Modified")
        http_etag = response.headers.get("ETag")

    if len(payload) > MAX_PDF_BYTES:
        raise ValueError(f"PDF exceeds {MAX_PDF_BYTES} byte safety limit")
    if not payload.startswith(b"%PDF-"):
        raise ValueError(f"response is not a PDF (Content-Type: {content_type or 'missing'})")
    destination.write_bytes(payload)
    return {
        "final_url": final_url,
        "content_type": content_type,
        "http_etag": http_etag,
        "http_last_modified": http_last_modified,
        "byte_count": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def ingest_all(store_dir: Path, manifest_path: Path) -> dict[str, Any]:
    """Download, hash, store, and immediately re-verify all six official PDFs."""
    records = []
    with tempfile.TemporaryDirectory(prefix="imia-clay-pdfs-") as temp:
        temp_dir = Path(temp)
        for problem_id, url in OFFICIAL_STATEMENTS.items():
            local_pdf = temp_dir / f"{problem_id}.pdf"
            transport = _download_official_pdf(url, local_pdf)
            artifact = ingest_artifact_file(
                local_pdf,
                store_dir,
                artifact_id=f"clay-official-{problem_id}",
                kind="official_clay_problem_statement_pdf",
                source_url=url,
                source_revision=f"sha256:{transport['sha256']}",
                media_type="application/pdf",
                max_bytes=MAX_PDF_BYTES,
            )
            integrity = verify_stored_artifact(
                artifact, store_dir=store_dir, max_bytes=MAX_PDF_BYTES
            )
            if not integrity["valid"]:
                raise RuntimeError(f"stored artifact failed integrity verification: {problem_id}")
            records.append({
                "problem_id": problem_id,
                "transport": transport,
                "artifact": artifact,
                "integrity_verification": integrity,
            })

    manifest = {
        "schema": "imia.millennium.official-pdf-ingestion.v1",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_authority": "Clay Mathematics Institute",
        "record_count": len(records),
        "records": records,
        "interpretation": {
            "byte_integrity": "VERIFIED",
            "mathematical_review": "NOT_ASSESSED",
            "transcription_accuracy": "NOT_ASSESSED",
            "proof_validity": "NOT_ASSESSED",
            "millennium_problem_resolution": "NOT_ASSESSED",
        },
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=Path("artifacts/millennium"))
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("research/millennium/official_pdf_ingestion_manifest.json"),
    )
    args = parser.parse_args()
    manifest = ingest_all(args.store, args.manifest)
    print(json.dumps({
        "record_count": manifest["record_count"],
        "retrieved_at_utc": manifest["retrieved_at_utc"],
        "manifest": str(args.manifest),
        "artifacts": [
            {
                "problem_id": record["problem_id"],
                "sha256": record["artifact"]["sha256"],
                "byte_count": record["artifact"]["byte_count"],
                "integrity_valid": record["integrity_verification"]["valid"],
            }
            for record in manifest["records"]
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
