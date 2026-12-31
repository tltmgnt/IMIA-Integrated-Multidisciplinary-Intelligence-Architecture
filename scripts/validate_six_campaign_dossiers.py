"""Validate the six-campaign cycle's durable dossier and evidence manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

EXPECTED_CAMPAIGNS = {
    "riemann-hypothesis",
    "navier-stokes",
    "yang-mills-mass-gap",
    "hodge-conjecture",
    "birch-swinnerton-dyer",
    "p-vs-np",
}


def validate_campaign_run(root: str | Path) -> dict[str, object]:
    """Fail closed on missing, duplicate, promoted, or tampered campaign evidence."""
    directory = Path(root)
    # The producer writes immutable run directories beneath --out. Accept
    # either the exact run directory or its output parent, but never guess
    # when the parent contains zero or multiple candidate runs.
    if not (directory / "results.json").is_file():
        candidates = sorted(
            path for path in directory.iterdir()
            if path.is_dir()
            and (path / "results.json").is_file()
            and (path / "manifest.json").is_file()
        ) if directory.is_dir() else []
        if len(candidates) != 1:
            raise ValueError(
                "expected exactly one campaign run directory beneath output root"
            )
        directory = candidates[0]
    result_path = directory / "results.json"
    manifest_path = directory / "manifest.json"
    if not result_path.is_file() or not manifest_path.is_file():
        raise ValueError("campaign aggregate result or manifest is missing")
    report = json.loads(result_path.read_text(encoding="utf-8"))
    campaigns = report.get("campaigns")
    if not isinstance(campaigns, list) or len(campaigns) != len(EXPECTED_CAMPAIGNS):
        raise ValueError("expected exactly six campaign records")
    actual = [item.get("problem_id") for item in campaigns]
    if set(actual) != EXPECTED_CAMPAIGNS or len(set(actual)) != len(EXPECTED_CAMPAIGNS):
        raise ValueError("campaign identity set is incomplete, duplicated, or unexpected")
    for campaign in campaigns:
        problem_id = campaign["problem_id"]
        dossier = directory / f"{problem_id}.json"
        if not dossier.is_file():
            raise ValueError(f"campaign dossier missing: {problem_id}")
        if json.loads(dossier.read_text(encoding="utf-8")) != campaign:
            raise ValueError(f"campaign dossier disagrees with aggregate: {problem_id}")
        if campaign.get("solution_claim") is not False or campaign.get("assurance") != "BLOCKED":
            raise ValueError(f"unsupported evidence promotion: {problem_id}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not manifest:
        raise ValueError("manifest must be a non-empty object")
    for name, expected_digest in manifest.items():
        # The manifest cannot hash itself: doing so would require a recursive
        # digest definition. Only safe, sibling JSON artifact names are accepted.
        if (
            not isinstance(name, str)
            or Path(name).name != name
            or Path(name).suffix != ".json"
            or name == manifest_path.name
        ):
            raise ValueError(f"manifest contains an invalid artifact name: {name!r}")
        artifact = directory / name
        if not artifact.is_file():
            raise ValueError(f"manifest artifact missing: {name}")
        actual_digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        if actual_digest != expected_digest:
            raise ValueError(f"manifest digest mismatch: {name}")
    # The manifest inventories every JSON dossier except itself. Including
    # manifest.json would create an impossible self-referential SHA-256 entry.
    actual_files = {
        path.name for path in directory.glob("*.json")
        if path.name != manifest_path.name
    }
    if set(manifest) != actual_files:
        raise ValueError("manifest does not enumerate the complete JSON dossier set")
    return {
        "campaign_count": len(campaigns),
        "dossier_count": len(campaigns),
        "manifest_artifact_count": len(manifest),
        "assurance": report.get("assurance"),
        "solution_claim": report.get("solution_claim"),
        "status": "PASS",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate_campaign_run(args.run_directory), sort_keys=True))


if __name__ == "__main__":
    main()
