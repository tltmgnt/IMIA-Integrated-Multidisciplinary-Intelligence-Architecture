"""Extract source-linked text and review tasks; never certify mathematical content."""
import argparse
import hashlib
import json
from pathlib import Path

from imia.millennium_artifact_store import verify_stored_artifact


def extract(manifest_path: Path, store: Path, output: Path) -> dict:
    from pypdf import PdfReader

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = manifest["records"]
    if len(records) != 6 or len({r["problem_id"] for r in records}) != 6:
        raise ValueError("expected six distinct problem records")
    output.mkdir(parents=True, exist_ok=True)
    tasks = []
    for record in records:
        artifact = record["artifact"]
        if not verify_stored_artifact(artifact, store_dir=store)["valid"]:
            raise ValueError("source integrity failure")
        digest = artifact["sha256"]
        pdf = store / "sha256" / digest[:2] / digest
        reader = PdfReader(str(pdf))
        pages = []
        for i, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            pages.append({"page": i, "text": text})
        if not any(p["text"].strip() for p in pages):
            raise ValueError("no extractable text: " + record["problem_id"])
        data = {"problem_id": record["problem_id"], "source_sha256": digest,
                "source_url": artifact["source_url"], "pages": pages,
                "status": "EXTRACTED_UNREVIEWED",
                "warning": "PDF text may corrupt equations; compare against source pages."}
        name = record["problem_id"] + ".json"
        payload = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
        (output / name).write_bytes(payload)
        tasks.append({"problem_id": record["problem_id"], "source_sha256": digest,
                      "extraction_file": name, "extraction_sha256": hashlib.sha256(payload).hexdigest(),
                      "page_count": len(pages), "status": "REVIEW_REQUIRED",
                      "tasks": ["Transcribe exact official statement and quantifiers",
                                "Check assumptions and definitions against source pages",
                                "Review equations and symbols visually",
                                "Record candidate proof and independent verification evidence"]})
    result = {"schema": "imia.millennium.statement-review.v1", "tasks": tasks,
              "proof_validity": "NOT_ASSESSED", "statement_accuracy": "NOT_ASSESSED"}
    (output / "review_tasks.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("research/millennium/official_pdf_ingestion_manifest.json"))
    parser.add_argument("--store", type=Path, default=Path("artifacts/millennium"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/millennium-extracted"))
    args = parser.parse_args()
    result = extract(args.manifest, args.store, args.output)
    print("Created review tasks:", len(result["tasks"]))


if __name__ == "__main__":
    main()
