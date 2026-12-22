"""Build review-only obligations from source-linked extraction artifacts."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from imia.proof_obligations import from_review_tasks, validate_registry


def build(tasks_path: Path, output: Path) -> dict:
    data = json.loads(tasks_path.read_text(encoding="utf-8"))
    if data.get("schema") != "imia.millennium.statement-review.v1":
        raise ValueError("unsupported review schema")
    tasks = data["tasks"]
    if len(tasks) != 6 or len({t["problem_id"] for t in tasks}) != 6:
        raise ValueError("expected six distinct problems")
    root = tasks_path.parent.resolve()
    for task in tasks:
        path = (root / task["extraction_file"]).resolve()
        if path.parent != root:
            raise ValueError("invalid extraction path")
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != task["extraction_sha256"]:
            raise ValueError("extraction digest mismatch")
        extracted = json.loads(payload)
        if (extracted["problem_id"] != task["problem_id"] or
                extracted["source_sha256"] != task["source_sha256"] or
                extracted["status"] != "EXTRACTED_UNREVIEWED" or
                task["status"] != "REVIEW_REQUIRED"):
            raise ValueError("source linkage or review status mismatch")
    obligations = from_review_tasks(tasks)
    validate_registry(obligations)
    result = {"schema": "imia.millennium.obligations.v1",
              "review_tasks_sha256": hashlib.sha256(tasks_path.read_bytes()).hexdigest(),
              "proof_validity": "NOT_ASSESSED",
              "obligations": [asdict(item) for item in obligations]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=Path, default=Path("artifacts/millennium-extracted/review_tasks.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/millennium-obligations/registry.json"))
    args = parser.parse_args()
    result = build(args.tasks, args.output)
    print("Created review-only obligations:", len(result["obligations"]))


if __name__ == "__main__":
    main()
