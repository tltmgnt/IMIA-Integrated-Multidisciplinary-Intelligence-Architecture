"""Real Lean integration; opt in with IMIA_LEAN_INTEGRATION=1."""
import hashlib
import os
from pathlib import Path

import pytest
from imia.lean_proof_graph import extract_graph

pytestmark = pytest.mark.skipif(
    os.environ.get("IMIA_LEAN_INTEGRATION") != "1",
    reason="requires the pinned Lean toolchain and Lake",
)


def test_real_selected_graph():
    project = Path(__file__).parent / "fixtures" / "lean_graph"
    source = project / "Fixture.lean"
    spec = {
        "schema": "imia.reviewed-lean-specification.v1",
        "specification_id": "fixture-only",
        "target_claim_id": "fixture-only",
        "theorem_name": "Fixture.root",
        "source_path": "Fixture.lean",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "proposition": "For any p, p implies p.",
        "reviewer": "fixture author",
        "reviewed_at": "2026-01-01T00:00:00Z",
        "review_attestation": "Synthetic test fixture; not a research claim.",
    }
    result = extract_graph(source, project_dir=project,
                           approved_specification=spec,
                           names=["Fixture.root", "Fixture.a", "Fixture.b", "Fixture.c"])
    graph = result["dependencies"]
    assert graph == {"Fixture.a": ["Fixture.c"], "Fixture.b": ["Fixture.c"],
                     "Fixture.c": [], "Fixture.root": ["Fixture.a", "Fixture.b"]}
    assert result["claim_promoted"] is False
    assert result["logical_necessity_proven"] is False
