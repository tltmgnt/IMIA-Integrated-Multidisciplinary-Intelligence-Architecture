"""M50: execute a fixed, reviewed Lean fixture, never arbitrary input.

A failed removal is evidence about this fixture only, not logical necessity.
The local Lean toolchain is trusted; subprocess execution is not sandboxed.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

PREAMBLE = """import Lean
namespace IMIAM50
"""
LEMMA = """theorem helper : True := True.intro
"""
PROOF = """theorem target : True := helper
"""
END = """#print axioms target
end IMIAM50
"""


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_fixture(project_dir, timeout_seconds=60):
    """Run baseline and a missing-lemma variant in a trusted Lake project."""
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 600:
        raise ValueError("timeout must be 1..600 seconds")
    project = Path(project_dir).resolve(strict=True)
    if not ((project / "lakefile.lean").is_file() or
            (project / "lakefile.toml").is_file()):
        raise ValueError("Lake project required")
    variants = {"baseline": PREAMBLE + LEMMA + PROOF + END,
                "remove_helper": PREAMBLE + PROOF + END}
    results = {}
    for name, source in variants.items():
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                suffix=".lean", prefix="imia50_", dir=project, delete=False) as f:
            path = Path(f.name)
            f.write(source)
        try:
            try:
                proc = subprocess.run(["lake", "env", "lean", path.name],
                    cwd=project, capture_output=True, text=True,
                    timeout=timeout_seconds, check=False)
                status = "passed" if proc.returncode == 0 else "failed"
                results[name] = {"status": status, "returncode": proc.returncode,
                    "stdout_sha256": sha(proc.stdout), "stderr_sha256": sha(proc.stderr),
                    "diagnostic": (proc.stdout + proc.stderr)[-2000:]}
            except subprocess.TimeoutExpired:
                results[name] = {"status": "timeout"}
            except OSError as exc:
                results[name] = {"status": "execution_error", "error": str(exc)}
        finally:
            path.unlink(missing_ok=True)
        results[name]["source_sha256"] = sha(source)
    baseline = results["baseline"]["status"]
    removal = results["remove_helper"]["status"]
    if baseline != "passed":
        classification = "baseline_not_established"
    elif removal == "passed":
        classification = "variant_accepted"
    elif removal == "failed":
        classification = "variant_failed_review_required"
    else:
        classification = "inconclusive"
    report = {"schema": "imia.executable-proof-assurance/1.0",
        "fixture": "IMIAM50.helper", "results": results,
        "classification": classification, "logical_necessity_proven": False,
        "claim_promoted": False, "human_review_required": True,
        "environment_provenance": "not_collected",
        "scope": "fixed fixture only; not an independent reproduction"}
    report["evidence_sha256"] = sha(json.dumps(report, sort_keys=True,
                                               separators=(",", ":")))
    return report
