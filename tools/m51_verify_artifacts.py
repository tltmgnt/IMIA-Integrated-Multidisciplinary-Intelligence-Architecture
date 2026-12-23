"""Verify M50/M51 artifacts against their manifest and assurance boundaries."""
import hashlib
import json
from pathlib import Path
import sys
from imia.six_campaign_cycle import IDS, digest


def verify(root):
    manifest = json.loads((root / "manifest.json").read_text())
    expected = {"results.json", "cross-problem.json"} | {p + ".json" for p in IDS}
    if set(manifest) != expected:
        raise ValueError("unexpected manifest entries")
    for name, sha in manifest.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != sha:
            raise ValueError("artifact digest mismatch: " + name)
    report = json.loads((root / "results.json").read_text())
    payload = dict(report)
    if payload.pop("digest") != digest(payload):
        raise ValueError("report digest mismatch")
    campaigns = report["campaigns"]
    assessments = report["researchos_assessments"]
    if [c["problem_id"] for c in campaigns] != list(IDS):
        raise ValueError("campaign mismatch")
    if [a["problem_id"] for a in assessments] != list(IDS):
        raise ValueError("assessment mismatch")
    if report["solution_claim"] is not False or report["assurance"] != "BLOCKED":
        raise ValueError("unexpected report promotion")
    for c, a in zip(campaigns, assessments):
        if json.loads((root / (c["problem_id"] + ".json")).read_text()) != c:
            raise ValueError("dossier mismatch")
        if c["probe_digest"] != digest(c["probe"]) or a["probe_digest"] != c["probe_digest"]:
            raise ValueError("probe digest mismatch")
        if a["status"] != "SUPPORTED" or a["assurance"] != "BLOCKED":
            raise ValueError("unexpected assessment status")
        if a["solution_claim"] is not False or a["formal_proof"] != "NOT_RUN" or a["independent_reproduction"] != "NOT_RUN":
            raise ValueError("unsupported proof or reproduction")
        if not a["audit"]:
            raise ValueError("missing controller audit")
    if json.loads((root / "cross-problem.json").read_text()) != report["cross_problem"]:
        raise ValueError("cross-problem mismatch")


if __name__ == "__main__":
    roots = sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir())
    if not roots:
        raise SystemExit("no research cycles found")
    for root in roots:
        verify(root)
    print(f"Verified {len(roots)} cycle(s); integrity only, not authenticity or proof")
