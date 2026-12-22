import pytest

from imia.contradiction_resolution import resolve_contradiction_candidates


def candidate():
    return {
        "left_package": "pkg-A",
        "right_package": "pkg-B",
        "status": "REQUIRES_REVIEW",
        "differing_result_fields": ["objective_value", "assignment"],
    }


def test_generates_all_competing_explanations_without_selecting_winner():
    result = resolve_contradiction_candidates([candidate()])
    case = result["cases"][0]
    assert len(case["competing_explanations"]) == 5
    assert {x["status"] for x in case["competing_explanations"]} == {"OPEN_ALTERNATIVE"}
    assert case["resolution_state"] == "UNRESOLVED"
    assert result["governance"]["winning_theory_selected"] is False


def test_explicit_diagnostic_signal_marks_only_matching_alternative():
    initial = resolve_contradiction_candidates([candidate()])
    case_id = initial["cases"][0]["contradiction_id"]
    result = resolve_contradiction_candidates(
        [candidate()],
        diagnostic_observations={case_id: ["software_version_mismatch"]},
    )
    by_category = {x["category"]: x for x in result["cases"][0]["competing_explanations"]}
    assert by_category["EXECUTION_OR_ENVIRONMENT_ERROR"]["status"] == "SIGNAL_OBSERVED"
    assert by_category["DATA_OR_PROVENANCE_ERROR"]["status"] == "OPEN_ALTERNATIVE"
    assert result["cases"][0]["resolution_state"] == "UNRESOLVED"


def test_unknown_signal_fails_closed():
    initial = resolve_contradiction_candidates([candidate()])
    case_id = initial["cases"][0]["contradiction_id"]
    with pytest.raises(ValueError):
        resolve_contradiction_candidates(
            [candidate()], diagnostic_observations={case_id: ["theory_is_wrong"]}
        )


def test_rejects_unreviewable_or_malformed_candidate():
    with pytest.raises(ValueError):
        resolve_contradiction_candidates([{
            "left_package": "a", "right_package": "b",
            "status": "FALSE", "differing_result_fields": ["objective_value"],
        }])


def test_empty_input_is_valid_and_no_claim_is_accepted():
    result = resolve_contradiction_candidates([])
    assert result["summary"]["unique_cases"] == 0
    assert result["cases"] == []
    assert result["governance"]["scientific_acceptance"] == "NOT_EVALUATED"
