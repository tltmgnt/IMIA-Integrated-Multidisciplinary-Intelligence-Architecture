from imia.millennium import get_problem, list_problems, research_plan


def test_registry_contains_six_distinct_tracks():
    problems = list_problems()
    assert len(problems) == 6
    assert len({problem.id for problem in problems}) == 6


def test_each_problem_has_obligations_and_verification_boundary():
    for problem in list_problems():
        assert problem.core_obligations
        assert problem.computational_support
        assert problem.formal_verification_boundary
        assert problem.acceptance_criteria


def test_research_plan_does_not_claim_solution():
    plan = research_plan("riemann-hypothesis")
    assert plan["claim_state"] == "PROPOSED"
    assert plan["solution_claim"] is False
    assert plan["workflow"][0] == "freeze_official_problem_statement"


def test_unknown_problem_is_rejected():
    try:
        get_problem("not-a-millennium-problem")
    except KeyError as error:
        assert "unknown Millennium problem" in str(error)
    else:
        raise AssertionError("unknown problem ID must be rejected")
