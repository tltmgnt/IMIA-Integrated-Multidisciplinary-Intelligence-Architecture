"""Verify generated cycle artifacts and separately versioned research dossiers."""
import hashlib
import json
from pathlib import Path
import sys
from imia.six_campaign_cycle import IDS, digest


def verify_generated_cycle(root):
    manifest = json.loads((root / "manifest.json").read_text())
    expected = {"results.json", "cross-problem.json"} | {p + ".json" for p in IDS}
    if set(manifest) != expected:
        raise ValueError("unexpected generated-cycle manifest entries")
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


def verify_evidence_bundle(root):
    """Validate a human-authored dossier bundle without treating it as a run manifest."""
    manifest = json.loads((root / "evidence-manifest.json").read_text())
    if manifest.get("schema") != "imia.evidence-manifest.v1":
        raise ValueError("unsupported evidence-manifest schema")
    if not manifest.get("cycle_id") or not manifest.get("source_commit"):
        raise ValueError("evidence bundle missing cycle or source commit")
    expected_dossiers = {
        "riemann-hypothesis.md", "navier-stokes.md", "yang-mills.md",
        "hodge.md", "bsd.md", "p-vs-np.md",
    }
    if set(manifest.get("campaign_dossiers", [])) != expected_dossiers:
        raise ValueError("evidence bundle campaign dossier list mismatch")
    required = expected_dossiers | {
        "README.md", "cross-problem-discovery.md", "unresolved-obligations.md",
        "results.json", "evidence-manifest.json", "execution-audit.json",
    }
    missing = sorted(name for name in required if not (root / name).is_file())
    if missing:
        raise ValueError("evidence bundle files missing: " + ", ".join(missing))
    results = json.loads((root / "results.json").read_text())
    if results.get("cycle_id") != manifest["cycle_id"]:
        raise ValueError("evidence bundle cycle ID mismatch")
    if results.get("status") != manifest.get("status"):
        raise ValueError("evidence bundle status mismatch")
    if results.get("targets_solved") != []:
        raise ValueError("initial evidence bundle must not claim solved targets")
    if len(results.get("campaigns", [])) != 6:
        raise ValueError("evidence bundle must contain six campaign summaries")
    execution = json.loads((root / "execution-audit.json").read_text())
    if execution.get("schema") != "imia.open-ended-cycle-execution-audit.v1":
        raise ValueError("unsupported execution-audit schema")
    if execution.get("counts", {}).get("campaigns_total") != 6:
        raise ValueError("execution audit campaign count mismatch")
    if execution.get("assurance") != "BLOCKED_MISSING_PROVENANCE":
        raise ValueError("execution audit assurance mismatch")
    if execution.get("solution_claim") is not False or execution.get("proof_claim") is not False:
        raise ValueError("execution audit contains an unsupported claim")
    if manifest.get("execution_audit", {}).get("path") != "execution-audit.json":
        raise ValueError("evidence manifest does not bind execution audit")


def verify(root):
    generated = root / "manifest.json"
    evidence = root / "evidence-manifest.json"
    if generated.is_file() and evidence.is_file():
        raise ValueError("ambiguous cycle directory has two manifest types")
    if generated.is_file():
        verify_generated_cycle(root)
    elif evidence.is_file():
        verify_evidence_bundle(root)
    else:
        raise ValueError("unrecognized cycle directory: " + str(root))


if __name__ == "__main__":
    roots = sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir())
    if not roots:
        raise SystemExit("no research cycles found")
    for root in roots:
        verify(root)
    print(f"Verified {len(roots)} cycle directory(ies); generated digests and dossier schemas checked, not proof")
