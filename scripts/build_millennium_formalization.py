"""Generate empty formalization drafts; never infer mathematical statements."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from imia.formalization_spec import draft_from_obligation


def build(registry: Path, output: Path) -> dict:
    raw = registry.read_bytes()
    data = json.loads(raw)
    if data.get("schema") != "imia.millennium.obligations.v1":
        raise ValueError("unsupported registry schema")
    items = data["obligations"]
    if len(items) != 6 or len({x["problem_id"] for x in items}) != 6:
        raise ValueError("expected six distinct problems")
    if len({x["id"] for x in items}) != 6:
        raise ValueError("duplicate obligation")
    specs = [draft_from_obligation(item) for item in items]
    result = {"schema": "imia.millennium.formalization-drafts.v1",
              "registry_sha256": hashlib.sha256(raw).hexdigest(),
              "proof_validity": "NOT_ASSESSED",
              "specifications": [{**asdict(s), "missing_fields": s.missing_fields()}
                                 for s in specs]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, default=Path("artifacts/millennium-obligations/registry.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/millennium-formalization/drafts.json"))
    args = parser.parse_args()
    result = build(args.registry, args.output)
    print("Draft specifications:", len(result["specifications"]))


if __name__ == "__main__":
    main()
