import json
from pathlib import Path

import pytest

jsonschema = pytest.importorskip("jsonschema")

ROOT = Path(__file__).resolve().parents[1]


def _schema(name):
    return json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8"))


def _valid_manifest():
    return {
        "batch_id": "pilot-2026-01",
        "protocol_version": "tic-annotation-pilot-v1",
        "rubric_version": "gap-urgency-v1",
        "created_utc": "2026-12-23T12:00:00Z",
        "dataset_role": "pilot",
        "domains": ["biology", "physics"],
        "item_count": 12,
        "minimum_annotators_per_item": 2,
        "randomization_seed": 20261223,
        "blinding": {
            "independent_rating": True,
            "model_scores_hidden": True,
            "other_ratings_hidden": True,
            "randomized_item_order": True,
            "same_context_for_all_annotators": True,
        },
        "shared_context_sha256": "a" * 64,
        "inclusion_criteria": ["Predefined target-relative gaps"],
        "exclusion_criteria": ["Ambiguous item identity"],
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


def test_batch_manifest_schema_accepts_complete_blinded_pilot():
    schema = _schema("tic_annotation_batch.schema.json")
    validator = jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.FormatChecker()
    )
    assert list(validator.iter_errors(_valid_manifest())) == []


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("blinding", "model_scores_hidden"), False),
        (("blinding", "other_ratings_hidden"), False),
        (("privacy", "direct_identifiers_excluded"), False),
        (("raw_annotations_immutable",), False),
        (("minimum_annotators_per_item",), 1),
        (("shared_context_sha256",), "not-a-digest"),
        (("rubric_version",), "unversioned"),
    ],
)
def test_batch_manifest_rejects_governance_or_provenance_drift(path, value):
    manifest = _valid_manifest()
    target = manifest
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    validator = jsonschema.Draft202012Validator(
        _schema("tic_annotation_batch.schema.json"),
        format_checker=jsonschema.FormatChecker(),
    )
    assert list(validator.iter_errors(manifest))


def test_annotation_record_schema_requires_rationale_and_pseudonymous_identity():
    validator = jsonschema.Draft202012Validator(
        _schema("tic_gap_annotation.schema.json")
    )
    valid = {
        "item_id": "gap-001",
        "domain": "biology",
        "annotator_id": "reviewer-07",
        "rubric_version": "gap-urgency-v1",
        "rating": 4,
        "rationale": "The missing dependency blocks interpretation.",
        "evidence_refs": ["dataset:abc123"],
    }
    assert list(validator.iter_errors(valid)) == []
    invalid = {**valid, "rating": 6}
    assert list(validator.iter_errors(invalid))
