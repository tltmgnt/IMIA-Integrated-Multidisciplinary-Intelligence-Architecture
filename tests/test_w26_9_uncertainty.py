import pytest

from imia.w26_9_uncertainty import summarize_paired_deltas


def test_reports_reproducible_paired_bootstrap_and_exact_sign_test():
    result = summarize_paired_deltas([1.0, 2.0, 3.0, 4.0], resamples=500, seed=17)
    repeated = summarize_paired_deltas([1.0, 2.0, 3.0, 4.0], resamples=500, seed=17)
    assert result == repeated
    assert result["mean_paired_delta_bits"] == 2.5
    assert result["positive_case_count"] == 4
    assert result["exact_two_sided_sign_test_p_value"] == 0.125
    interval = result["bootstrap"]["mean_delta_interval_bits"]
    assert interval[0] <= 2.5 <= interval[1]
    assert result["assumptions_verified"] is False


def test_sign_test_excludes_ties_and_reports_tie_count():
    result = summarize_paired_deltas([-1.0, 0.0, 2.0, 3.0], resamples=100)
    assert result["positive_case_count"] == 2
    assert result["negative_case_count"] == 1
    assert result["tie_case_count"] == 1
    assert result["exact_two_sided_sign_test_p_value"] == 1.0


def test_all_ties_have_no_sign_test_p_value():
    result = summarize_paired_deltas([0.0, 0.0], resamples=100)
    assert result["exact_two_sided_sign_test_p_value"] is None


@pytest.mark.parametrize("values", [[], [1.0], [1.0, float("nan")], [1.0, float("inf")], [True, 1.0]])
def test_rejects_invalid_deltas(values):
    with pytest.raises(ValueError):
        summarize_paired_deltas(values, resamples=100)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"confidence_level": 1.0},
        {"confidence_level": 0.0},
        {"resamples": 99},
        {"resamples": True},
        {"seed": True},
    ],
)
def test_rejects_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        summarize_paired_deltas([1.0, -1.0], **kwargs)
