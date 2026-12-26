#!/usr/bin/env python3
"""Validate integrity and claim boundaries of a completed IMIA six-campaign artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

CAMPAIGNS = (
    "riemann-hypothesis",
    "navier-stokes",
    "yang-mills-mass-gap",
    "hodge-conjecture",
    "birch-swinnerton-dyer",
    "p-vs-np",
)
REPLAY_IDS = ("P1-RH", "P1-NS", "P1-YM", "P1-HODGE", "P1-BSD", "P1-PNP")


class ValidationError(ValueError):
    """Raised when an artifact violates the evidence-integrity contract."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_digest(value: dict[str, Any]) -> str:
    payload = {key: item for key, item in value.items() if key != "digest"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"cannot read valid JSON: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValidationError(f"expected JSON object: {path}")
    return value


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def validate_cycle(cycle_dir: Path) -> dict[str, Any]:
    report = read_json(cycle_dir / "results.json")
    require(report.get("schema") == "imia.six-campaign-cycle/1", "unsupported internal cycle schema")
    require(report.get("digest") == canonical_digest(report), "internal cycle digest mismatch")

    manifest = read_json(cycle_dir / "manifest.json")
    actual_json = {
        path.name for path in cycle_dir.glob("*.json") if path.name != "manifest.json"
    }
    require(set(manifest) == actual_json, "internal artifact manifest does not cover exactly the JSON artifacts")
    for name, expected_hash in manifest.items():
        path = cycle_dir / name
        require(path.is_file(), f"manifest artifact missing: {name}")
        require(sha256(path) == expected_hash, f"artifact SHA-256 mismatch: {name}")

    campaign_records = report.get("campaigns")
    require(isinstance(campaign_records, list), "internal campaigns must be a list")
    by_id = {item.get("problem_id"): item for item in campaign_records if isinstance(item, dict)}
    require(set(by_id) == set(CAMPAIGNS), "internal campaign IDs do not match the six required campaigns")
    require(len(campaign_records) == len(CAMPAIGNS), "duplicate or malformed internal campaign records")

    for campaign_id in CAMPAIGNS:
        record = by_id[campaign_id]
        dossier_path = cycle_dir / f"{campaign_id}.json"
        dossier = read_json(dossier_path)
        require(dossier == record, f"dossier content differs from aggregate record: {campaign_id}")
        require(record.get("solution_claim") is False, f"solution claim must remain false: {campaign_id}")
        require(record.get("formal_proof") == "NOT_RUN", f"formal proof state is overstated: {campaign_id}")
        require(
            record.get("independent_reproduction") == "NOT_RUN",
            f"independent reproduction state is overstated: {campaign_id}",
        )
        require(record.get("assurance") == "BLOCKED", f"campaign assurance must remain blocked: {campaign_id}")

    require(report.get("solution_claim") is False, "internal cycle solution_claim must be false")
    require(report.get("assurance") == "BLOCKED", "internal cycle assurance must remain BLOCKED")
    cross = report.get("cross_problem", [])
    require(
        all(item.get("status") == "PROPOSED" for item in cross if isinstance(item, dict)),
        "cross-problem hypotheses cannot be auto-promoted",
    )
    return {
        "internal_campaigns": list(CAMPAIGNS),
        "internal_artifacts_hash_verified": len(manifest),
        "internal_cycle_digest_verified": True,
    }


def validate_replay(replay_dir: Path) -> dict[str, Any]:
    aggregate = read_json(replay_dir / "results.json")
    require(aggregate.get("schema") == "imia.external-replay-results.v1", "unsupported external replay schema")
    manifest_path = replay_dir / "manifest.json"
    require(manifest_path.is_file(), "external replay manifest missing")
    require(sha256(manifest_path) == aggregate.get("manifest_sha256"), "external replay manifest digest mismatch")
    manifest = read_json(manifest_path)
    pins = {item.get("id"): item.get("commit") for item in manifest.get("campaigns", [])}
    require(set(pins) == set(REPLAY_IDS), "external replay manifest does not contain exactly six campaign pins")

    records = aggregate.get("campaign_results")
    require(isinstance(records, list) and len(records) == len(REPLAY_IDS), "external replay must contain six records")
    by_id = {item.get("campaign_id"): item for item in records if isinstance(item, dict)}
    require(set(by_id) == set(REPLAY_IDS), "external replay campaign IDs do not match the six required campaigns")

    statuses: dict[str, str] = {}
    for campaign_id in REPLAY_IDS:
        record = by_id[campaign_id]
        require(record.get("requested_commit") == pins[campaign_id], f"requested pin mismatch: {campaign_id}")
        require(
            record.get("result_boundary") == "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
            f"replay boundary missing or changed: {campaign_id}",
        )
        result_path = replay_dir / f"{campaign_id}.result.json"
        require(result_path.is_file(), f"per-campaign replay record missing: {campaign_id}")
        require(read_json(result_path) == record, f"replay record differs from aggregate: {campaign_id}")
        if record.get("status") == "passed":
            require(record.get("checked_out_commit") == pins[campaign_id], f"checked-out commit mismatch: {campaign_id}")
            require(record.get("final_worktree_clean") is True, f"replay worktree not clean: {campaign_id}")
            require(
                all(record.get(f"git_{step}", {}).get("status") == "passed"
                    for step in ("init", "remote", "fetch", "checkout")),
                f"Git checkout evidence incomplete: {campaign_id}",
            )
            require(
                all(item.get("status") == "passed" for item in record.get("commands", [])),
                f"successful replay contains a failed command: {campaign_id}",
            )
        statuses[campaign_id] = str(record.get("status", "missing"))

    require(
        aggregate.get("result_boundary") == "REPLAY_ONLY_NOT_INDEPENDENT_MATHEMATICAL_REPRODUCTION",
        "aggregate replay boundary missing or changed",
    )
    require(aggregate.get("targets_solved") == [], "external replay cannot assert solved targets")
    require(aggregate.get("independent_reproductions_accepted") == 0, "replay cannot accept independent reproductions")
    require(aggregate.get("expert_reviews_accepted") == 0, "replay cannot accept expert reviews")
    return {
        "external_campaigns": list(REPLAY_IDS),
        "external_replay_manifest_hash_verified": True,
        "external_replay_statuses": statuses,
    }


def validate_artifact(root: Path) -> dict[str, Any]:
    root = root.resolve()
    master_path = root / "results.json"
    master = read_json(master_path)
    require(master.get("schema") == "imia.full-research-cycle-results.v1", "unsupported master results schema")
    require(master.get("digest") == canonical_digest(master), "master results digest mismatch")
    require(master.get("result_boundary") == "ORCHESTRATED_RESEARCH_AND_SOURCE_REPLAY_NOT_INDEPENDENT_PROOF",
            "master result boundary missing or changed")
    require(master.get("mathematical_solution_claims") == [], "master results cannot assert mathematical solutions")
    require(master.get("independent_reproductions_accepted") == 0, "master results cannot auto-accept reproductions")
    require(master.get("formal_proofs_accepted") == 0, "master results cannot auto-accept formal proofs")
    require(master.get("expert_reviews_accepted") == 0, "master results cannot auto-accept expert reviews")

    phases = master.get("execution_phases", [])
    phase_map = {item.get("phase"): item for item in phases if isinstance(item, dict)}
    internal = phase_map.get("IMIA_SIX_TRACK_RESEARCH_CYCLE")
    external = phase_map.get("PINNED_EXTERNAL_SOURCE_REPLAY")
    require(internal is not None and external is not None, "master execution phases are incomplete")
    cycle_summary = validate_cycle(root / internal["directory"])
    replay_summary = validate_replay(root / external["directory"])
    require(internal.get("campaign_count") == 6, "master internal campaign count is not six")
    require(external.get("campaign_count") == 6, "master external replay count is not six")
    require(master.get("cross_campaign_discovery", {}).get("status") == "PROPOSED_ONLY",
            "cross-campaign discovery cannot be auto-promoted")

    return {
        "validation": "PASS",
        "master_run_id": master.get("run_id"),
        "master_status": master.get("status"),
        **cycle_summary,
        **replay_summary,
        "mathematical_solution_claims": 0,
        "formal_proofs_accepted": 0,
        "independent_reproductions_accepted": 0,
        "expert_reviews_accepted": 0,
        "claim_promotion": "NOT_PERMITTED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_root", type=Path)
    parser.add_argument("--summary-file", type=Path)
    args = parser.parse_args()
    try:
        summary = validate_artifact(args.artifact_root)
    except (ValidationError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps({"validation": "FAIL", "error": str(exc)}, indent=2))
        return 1
    rendered = json.dumps(summary, indent=2, sort_keys=True)
    print(rendered)
    if args.summary_file:
        args.summary_file.write_text(rendered + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
