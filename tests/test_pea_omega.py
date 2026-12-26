import copy
import json
import pytest
from imia.pea_omega import (build_measurement, calibration_metrics, fleiss_kappa,\n                            main, to_evidence_record)

def tga_report():
    return {
        "schema": "imia.tga.recursive-analysis.v1", "analysis_status": "ANALYZED",
        "root": {
            "gap_id": "root", "analysis_status": "ANALYZED",
            "comparison": {"gaps": {
                "missing_nodes": ["reviewer"], "extra_nodes": [],
                "missing_edges": [["claim", "reviewer"]], "extra_edges": [],
                "constraint_mismatches": {"review": {"current": "pending", "target": "done"}},
                "evidence_gaps": {"reproduction": {"current": None, "required": "REPRODUCED"}},
                "invariant_deltas": {"component_count": -1},
            }},
            "children": [{
                "gap_id": "child", "analysis_status": "ANALYZED",
                "comparison": {"gaps": {
                    "missing_nodes": [], "extra_nodes": ["unused"], "missing_edges": [],
                    "extra_edges": [], "constraint_mismatches": {}, "evidence_gaps": {},
                    "invariant_deltas": {},
                }}, "children": [],
            }],
        },
    }


def test_calibration_metrics_compute_brier_and_ece():
    result = calibration_metrics([
        {"probability": 0.9, "outcome": 1}, {"probability": 0.8, "outcome": 1},
        {"probability": 0.2, "outcome": 0}, {"probability": 0.1, "outcome": 0},
    ], bins=2)
    assert result["brier_score"] == pytest.approx(0.025)
    assert result["expected_calibration_error"] == pytest.approx(0.15)
    assert all("observed_rate_wilson_95" in item for item in result["bins"])


@pytest.mark.parametrize("probability", [-0.1, 1.1, float("nan"), float("inf"), True])
def test_calibration_rejects_invalid_probabilities(probability):
    with pytest.raises((TypeError, ValueError)):
        calibration_metrics([{"probability": probability, "outcome": 1},
                             {"probability": 0.5, "outcome": 0}])


def test_calibration_rejects_non_binary_outcomes():
    with pytest.raises(ValueError, match="outcome"):
        calibration_metrics([{"probability": 0.4, "outcome": 2},
                             {"probability": 0.5, "outcome": 0}])


def test_fleiss_kappa_three_raters():
    result = fleiss_kappa([["yes", "yes", "yes"], ["no", "no", "no"],
                           ["yes", "yes", "no"], ["no", "no", "no"]])
    assert result["status"] == "DESCRIPTIVE_ONLY"
    assert result["rater_count"] == 3
    assert -1 <= result["fleiss_kappa"] <= 1


def test_fleiss_kappa_rejects_ragged_rows():
    with pytest.raises(ValueError, match="rectangular"):
        fleiss_kappa([["yes", "no"], ["yes"]])


def test_build_measurement_maps_dimensions_and_binds_digest():
    result = build_measurement(
        tga_report(), measurement_id="pea-test-001",
        calibration_cases=[{"probability": 0.8, "outcome": 1},
                           {"probability": 0.3, "outcome": 0}],
        evaluator_ratings=[["yes", "yes", "no"], ["no", "no", "no"]],
    )
    dims = result["gap_measurements"]["dimensions"]
    assert dims["structural"]["observed_gap_items"] == 2
    assert dims["connectivity"]["observed_gap_items"] == 1
    assert dims["constraint"]["observed_gap_items"] == 1
    assert dims["evidence"]["observed_gap_items"] == 1
    assert dims["dynamic"]["status"] == "NOT_ASSESSED"
    assert dims["causal"]["status"] == "NOT_ASSESSED"
    assert result["calibration"]["status"] == "DESCRIPTIVE_ONLY"
    assert result["inter_rater_reliability"]["status"] == "DESCRIPTIVE_ONLY"
    assert result["governance"]["claim_promotion"] == "NOT_AUTHORIZED"
    assert len(result["measurement_digest"]) == 64


def test_measurement_is_deterministic():
    assert build_measurement(tga_report(), measurement_id="same") == build_measurement(
        tga_report(), measurement_id="same")


def test_incomplete_tga_report_fails_closed():
    report = tga_report()
    report["analysis_status"] = "INCOMPLETE"
    with pytest.raises(ValueError, match="complete TGA"):
        build_measurement(report, measurement_id="blocked")


def test_tga_digest_changes_when_input_changes():
    original = tga_report()
    changed = copy.deepcopy(original)
    changed["root"]["comparison"]["gaps"]["missing_nodes"].append("new")
    assert build_measurement(original, measurement_id="digest")["tga_report_digest"] != (
        build_measurement(changed, measurement_id="digest")["tga_report_digest"])


def test_missing_data_is_not_zero():
    result = build_measurement(tga_report(), measurement_id="empty")
    assert result["calibration"]["status"] == "NOT_PROVIDED"
    assert result["inter_rater_reliability"]["status"] == "NOT_PROVIDED"



def test_measurement_can_be_registered_as_researchos_evidence():
    from imia.evidence import EvidenceRecord

    measurement = build_measurement(tga_report(), measurement_id="evidence-bridge")
    record = to_evidence_record(
        measurement,
        evidence_id="pea-evidence-001",
        source_id="IMIA:TGA:research-assurance",
        locator="sha256:" + measurement["tga_report_digest"],
        collected_at="2026-12-26T00:00:00+00:00",
        reviewer="independent-reviewer",
    )
    assert isinstance(record, EvidenceRecord)
    assert record.evidence_type == "measurement"
    assert record.validate() == []
    assert record.metadata["claim_promotion"] == "NOT_AUTHORIZED"


def test_evidence_bridge_rejects_modified_measurement():
    measurement = build_measurement(tga_report(), measurement_id="tamper-check")
    measurement["governance"]["claim_promotion"] = "AUTHORIZED"
    with pytest.raises(ValueError, match="digest|non-promotion"):
        to_evidence_record(
            measurement, evidence_id="pea-evidence-002",
            source_id="IMIA:TGA:test", locator="test://report",
            collected_at="2026-12-26T00:00:00+00:00",
        )



def test_cli_runs_tga_measurement_and_exports_researchos_evidence(tmp_path):
    report_path = tmp_path / "tga.json"
    output_path = tmp_path / "pea.json"
    evidence_path = tmp_path / "evidence.json"
    report_path.write_text(json.dumps(tga_report()), encoding="utf-8")
    main([
        str(report_path),
        "--measurement-id", "cli-study",
        "--out", str(output_path),
        "--evidence-out", str(evidence_path),
        "--evidence-id", "pea-cli-evidence",
        "--source-id", "IMIA:TGA:cli",
        "--locator", "tga.json",
        "--collected-at", "2026-12-26T00:00:00+00:00",
        "--reviewer", "reviewer-1",
    ])
    measurement = json.loads(output_path.read_text(encoding="utf-8"))
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert measurement["schema"] == "imia.pea.measurement.v1"
    assert evidence["evidence_type"] == "measurement"
    assert evidence["metadata"]["claim_promotion"] == "NOT_AUTHORIZED"
