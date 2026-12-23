import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import importlib.util

REPORT_SCRIPT = ROOT / "scripts" / "tic_annotation_report.py"
REPORT_SPEC = importlib.util.spec_from_file_location("tic_annotation_report", REPORT_SCRIPT)
REPORT_MODULE = importlib.util.module_from_spec(REPORT_SPEC)
REPORT_SPEC.loader.exec_module(REPORT_MODULE)
build_annotation_batch_report = REPORT_MODULE.build_annotation_batch_report
BatchValidationError = REPORT_MODULE.BatchValidationError



def _manifest():
    return {
        "batch_id": "pilot-demo",
        "protocol_version": "tic-annotation-pilot-v1",
        "rubric_version": "gap-urgency-v1",
        "created_utc": "2026-12-23T12:00:00Z",
        "dataset_role": "pilot",
        "domains": ["biology", "physics"],
        "item_count": 2,
        "minimum_annotators_per_item": 2,
        "randomization_seed": 1234,
        "blinding": {
            "independent_rating": True,
            "model_scores_hidden": True,
            "other_ratings_hidden": True,
            "randomized_item_order": True,
            "same_context_for_all_annotators": True,
        },
        "shared_context_sha256": "a" * 64,
        "inclusion_criteria": ["Predefined gaps"],
        "exclusion_criteria": ["Ambiguous identity"],
        "missingness_policy": (
            "absent_record_is_missing; never impute; report item and annotator coverage"
        ),
        "raw_annotations_immutable": True,
        "adjudication_separate": True,
        "privacy": {
            "annotator_ids_pseudonymous": True,
            "identity_key_stored_separately": True,
            "direct_identifiers_excluded": True,
        },
    }


def _records():
    return [
        {"item_id": "b-1", "domain": "biology", "annotator_id": "a-1",
         "rubric_version": "gap-urgency-v1", "rating": 2, "rationale": "Localized impact."},
        {"item_id": "b-1", "domain": "biology", "annotator_id": "a-2",
         "rubric_version": "gap-urgency-v1", "rating": 3, "rationale": "Some downstream effect."},
        {"item_id": "p-1", "domain": "physics", "annotator_id": "a-1",
         "rubric_version": "gap-urgency-v1", "rating": 4, "rationale": "Critical dependency."},
        {"item_id": "p-1", "domain": "physics", "annotator_id": "a-2",
         "rubric_version": "gap-urgency-v1", "rating": 4, "rationale": "Critical dependency."},
    ]


def _write_batch(tmp_path, manifest=None, records=None):
    manifest_path = tmp_path / "manifest.json"
    annotations_path = tmp_path / "annotations.jsonl"
    manifest_path.write_text(json.dumps(manifest or _manifest()), encoding="utf-8")
    annotations_path.write_text(
        "".join(json.dumps(record) + "\n" for record in (records or _records())),
        encoding="utf-8",
    )
    return manifest_path, annotations_path


def test_batch_report_contains_digests_coverage_and_agreement(tmp_path):
    manifest_path, annotations_path = _write_batch(tmp_path)
    report = build_annotation_batch_report(manifest_path, annotations_path)
    assert report["validation_status"] == "valid"
    assert report["agreement_status"] == "computed"
    assert report["agreement"]["metric"] == "imia_quadratic_ordinal_krippendorff_alpha_v1"
    assert report["coverage"]["per_domain"]["biology"]["item_count"] == 1
    assert len(report["provenance"]["manifest_sha256"]) == 64
    assert len(report["provenance"]["annotations_jsonl_sha256"]) == 64
    assert report["privacy"]["raw_rationales_included"] is False
    assert report["scientific_truth_established"] is False


def test_batch_report_verifies_frozen_context_hash(tmp_path):
    context = tmp_path / "context.txt"
    context.write_text("same evidence packet", encoding="utf-8")
    import hashlib
    digest = hashlib.sha256(context.read_bytes()).hexdigest()
    manifest = _manifest()
    manifest["shared_context_sha256"] = digest
    manifest_path, annotations_path = _write_batch(tmp_path, manifest)
    report = build_annotation_batch_report(
        manifest_path, annotations_path, context_bundle_path=context
    )
    assert report["provenance"]["shared_context_digest_verified"] is True


def test_batch_report_does_not_compute_alpha_when_coverage_is_insufficient(tmp_path):
    records = _records()[:-1]
    manifest_path, annotations_path = _write_batch(tmp_path, records=records)
    report = build_annotation_batch_report(manifest_path, annotations_path)
    assert report["validation_status"] == "valid_with_coverage_gaps"
    assert report["agreement_status"] == "insufficient_annotator_coverage"
    assert report["agreement"] is None
    assert report["coverage"]["undercovered_item_ids"] == ["p-1"]


def test_batch_report_rejects_item_count_drift(tmp_path):
    manifest = _manifest()
    manifest["item_count"] = 3
    manifest_path, annotations_path = _write_batch(tmp_path, manifest)
    import pytest
    with pytest.raises(BatchValidationError, match="item_count"):
        build_annotation_batch_report(manifest_path, annotations_path)


def test_batch_report_rejects_context_hash_mismatch(tmp_path):
    context = tmp_path / "context.txt"
    context.write_text("changed context", encoding="utf-8")
    manifest_path, annotations_path = _write_batch(tmp_path)
    import pytest
    from scripts.tic_annotation_report import BatchValidationError
    with pytest.raises(BatchValidationError, match="SHA-256"):
        build_annotation_batch_report(
            manifest_path, annotations_path, context_bundle_path=context
        )


def test_annotation_report_cli_writes_json(tmp_path):
    manifest_path, annotations_path = _write_batch(tmp_path)
    output = tmp_path / "report.json"
    result = subprocess.run(
        [
            sys.executable, str(ROOT / "scripts" / "tic_annotation_report.py"),
            "--manifest", str(manifest_path),
            "--annotations", str(annotations_path),
            "--output", str(output),
        ],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["report_metric"] == "imia_tic_annotation_batch_report_v1"
    assert report["agreement_status"] == "computed"


def test_batch_report_rejects_duplicate_annotator_item_pairs(tmp_path):
    records = _records()
    records.append(dict(records[0]))
    manifest_path, annotations_path = _write_batch(tmp_path, records=records)
    import pytest
    from scripts.tic_annotation_report import BatchValidationError
    with pytest.raises(BatchValidationError, match="more than once"):
        build_annotation_batch_report(manifest_path, annotations_path)
