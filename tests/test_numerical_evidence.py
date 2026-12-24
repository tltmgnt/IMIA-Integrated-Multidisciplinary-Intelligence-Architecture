import pytest
from imia.numerical_evidence import dirichlet_eta_zeta_tail_bound, refinement_diagnostics


def test_eta_tail_bound_applies_only_in_absolute_convergence_domain():
    result = dirichlet_eta_zeta_tail_bound(2 + 0j, 100)
    assert result["status"] == "ANALYTIC_BOUND_FORMULA_APPLICABLE"
    assert result["bound"] > 0
    assert result["domain"] == "Re(s) > 1"
    assert "not an interval-certified bound" in result["caveat"]


@pytest.mark.parametrize("s", [0.5 + 10j, 1 + 2j, 0.9 + 0j])
def test_eta_tail_bound_fails_closed_outside_domain(s):
    result = dirichlet_eta_zeta_tail_bound(s, 4096)
    assert result["status"] == "UNAVAILABLE_HYPOTHESES_NOT_MET"
    assert result["bound"] is None


@pytest.mark.parametrize("n", [0, -1, True, 1.5])
def test_eta_tail_bound_rejects_invalid_n(n):
    with pytest.raises(ValueError):
        dirichlet_eta_zeta_tail_bound(2 + 0j, n)


@pytest.mark.parametrize("s", [complex(float("nan"), 0), complex(2, float("inf"))])
def test_eta_tail_bound_rejects_nonfinite_s(s):
    with pytest.raises(ValueError):
        dirichlet_eta_zeta_tail_bound(s, 10)


def test_refinement_is_diagnostic_not_a_convergence_claim():
    result = refinement_diagnostics([1.0, 0.6, 0.51, 0.502])
    assert result["status"] == "DIAGNOSTIC_ONLY"
    assert result["convergence_claim"] is False
    assert result["error_bound"] is None
    assert len(result["successive_absolute_differences"]) == 3
    assert result["successive_difference_ratios"][0] == pytest.approx(0.4 / 0.09)


def test_refinement_handles_zero_difference():
    result = refinement_diagnostics([1.0, 1.0, 1.0])
    assert result["successive_absolute_differences"] == [0.0, 0.0]
    assert result["successive_difference_ratios"] == [None]


@pytest.mark.parametrize("values", [[1.0], [], [1.0, float("nan")], [1.0, float("inf")]])
def test_refinement_rejects_insufficient_or_nonfinite_values(values):
    with pytest.raises(ValueError):
        refinement_diagnostics(values)
