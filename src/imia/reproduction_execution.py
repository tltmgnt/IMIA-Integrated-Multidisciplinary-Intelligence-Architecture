"""Execute bounded primary and alternate probes; persist auditable local artifacts."""
import argparse
import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone
from uuid import uuid4

from imia.domain_probes import run_six_domain_probe_cycle
from imia.alternate_probe_cycle import compare_cycle
from imia.campaign_evidence_registry import canonical_digest


def _write(path, payload):
    # Exclusive creation prevents accidental replacement of prior evidence.
    with path.open("x", encoding="utf-8") as f:
        json.dump(payload, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def execute(output_dir, cycle_id=None):
    """Run all six probes locally. Partial directories remain on failure."""
    if cycle_id is None:
        cycle_id = str(uuid4())
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ValueError("nonempty cycle_id required")
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    run = root / str(uuid4())
    run.mkdir()
    cycle = run_six_domain_probe_cycle(cycle_id)
    _write(run / "primary.json", cycle)
    comparison = compare_cycle(cycle)
    _write(run / "comparison.json", comparison)
    checks = {c["campaign_id"]: c for c in comparison["checks"]}
    for dossier in cycle["dossiers"]:
        cid = dossier["campaign_id"]
        _write(run / (cid + ".json"), {
            "schema": "imia.campaign-dossier.v1",
            "cycle_id": cycle_id, "cycle_digest": cycle["cycle_digest"],
            "primary": dossier, "alternate_comparison": checks[cid],
            "independent_operator_verified": False,
            "theorem_verified": False, "solution_claim": False,
        })
    manifest = {
        "schema": "imia.reproduction-execution.v1",
        "cycle_id": cycle_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "cycle_digest": cycle["cycle_digest"],
        "comparison_digest": comparison["comparison_digest"],
        "campaigns_executed": len(cycle["dossiers"]),
        "selected_observable_matches": comparison["selected_observable_matches"],
        "independent_operator_verified": False,
        "scientific_discovery_claim": False,
        "solution_claim": False, "theorem_verified": False,
        "status": "COMPLETED" if comparison["selected_observable_matches"] == 6 else "MISMATCH",
        "files": sorted(p.name for p in run.glob("*.json")),
    }
    manifest["manifest_digest"] = canonical_digest(manifest)
    _write(run / "manifest.json", manifest)
    return run, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--cycle-id")
    args = parser.parse_args()
    run, manifest = execute(args.output_dir, args.cycle_id)
    print(json.dumps({"directory": str(run), "manifest": manifest}, indent=2))
    return 0 if manifest["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
