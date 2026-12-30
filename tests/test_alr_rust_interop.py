"""Cross-language smoke test: Python-produced bundle checked by the Rust CLI."""
import json
import subprocess
import tempfile
from pathlib import Path
import pytest
from imia.alr import build_experiment_spec
from imia.alr_closed_loop import CandidateExperiment, ClosedLoopResearchEngine
from imia.alr_evidence import _canonical, create_evidence_bundle

def test_python_bundle_is_accepted_by_rust_verifier():
    root = Path(__file__).resolve().parents[1]
    binary = root / "rust" / "independent_review" / "target" / "debug" / "verify-alr-evidence"
    if not binary.exists():
        pytest.skip("Rust verifier binary is built by the dedicated CI step")
    spec = build_experiment_spec(
        experiment_id="python-rust-interop",
        title="Cross-language Ω evidence fixture",
        objective="Check Python UTF-8 evidence serialization against Rust verification.",
        sample_ids=["sample-interop"], instruments=["sim-instrument"],
        protocol=[{"step": 1, "action": "simulate"}],
        measurements=[{"name": "response Ω", "unit": "arb"}],
        constraints={"simulation": {"parameter_name": "dose", "parameters": {"dose": 2.0},
            "models": {"response Ω": {"base": 1.0, "slope": 2.0, "noise": 1e-7}}}},
    )
    result = ClosedLoopResearchEngine().run([
        CandidateExperiment(spec, expected_information_gain=1.0)
    ])
    bundle = create_evidence_bundle(spec, result,
        provenance={"producer": "python", "source_kind": "synthetic"})
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "bundle.json"
        path.write_text(json.dumps(bundle, allow_nan=False), encoding="utf-8")
        completed = subprocess.run([str(binary), str(path)],
            capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stderr + completed.stdout
    verdict = json.loads(completed.stdout)
    assert verdict["valid"] is True
    assert verdict["evidence_status"] == "SOFTWARE_EVIDENCE_VALIDATED_BY_RUST"
    assert verdict["measurement_count"] == 1


def test_python_canonical_json_uses_utf8_and_stable_float_form():
    assert _canonical({"omega": "Ω", "alpha": 2.0}) == '{"alpha":2.0,"omega":"Ω"}'


def test_invalid_json_is_rejected():
    root = Path(__file__).resolve().parents[1]
    binary = root / "rust" / "independent_review" / "target" / "debug" / "verify-alr-evidence"
    if not binary.exists():
        pytest.skip("Rust verifier binary is built by the dedicated CI step")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "invalid.json"
        path.write_text('{"schema":', encoding="utf-8")
        completed = subprocess.run([str(binary), str(path)],
            capture_output=True, text=True, check=False)
    assert completed.returncode == 2
    assert "INVALID_JSON" in completed.stderr
