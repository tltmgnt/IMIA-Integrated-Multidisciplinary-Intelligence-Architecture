from dataclasses import replace
import json

from imia.millennium import list_problems
from imia.millennium_formalization import (
    PACKAGE_STATUS, TARGET_STATUS, get_formalization,
    list_formalizations, validate_formalization,
)

def test_formalization_engine_covers_all_six_problem_tracks():
    packages = list_formalizations()
    assert [item.problem_id for item in packages] == [p.id for p in list_problems()]
    for package in packages:
        assert validate_formalization(package) == []
        assert package.package_status == PACKAGE_STATUS
        assert package.statement_source_status == "OFFICIAL_STATEMENT_NOT_YET_FROZEN"
        assert package.mathematical_objects
        assert len(package.targets) == 1
        assert package.targets[0].status == TARGET_STATUS
        assert package.targets[0].lean_declaration is None

def test_main_target_is_traceable_to_existing_problem_registry():
    for problem in list_problems():
        assert get_formalization(problem.id).targets[0].statement == problem.target

def test_scaffold_cannot_be_promoted_to_formalized_or_proven():
    package = get_formalization("riemann-hypothesis")
    changed_object = replace(package.mathematical_objects[0], formalization_status="FORMALIZED")
    changed_package = replace(package, mathematical_objects=(changed_object,) + package.mathematical_objects[1:])
    assert any("cannot be marked formalized" in error for error in validate_formalization(changed_package))
    changed_target = replace(package.targets[0], status="PROVED", lean_declaration="RiemannRH")
    changed_package = replace(package, targets=(changed_target,))
    errors = validate_formalization(changed_package)
    assert any("target must remain open" in error for error in errors)
    assert any("cannot claim a Lean declaration" in error for error in errors)

def test_unknown_problem_is_rejected():
    try:
        get_formalization("not-a-millennium-problem")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown problem must be rejected")

def test_package_json_shape_is_serializable():
    package = get_formalization("p-vs-np")
    decoded = json.loads(json.dumps(package.to_dict()))
    assert decoded["schema"] == "imia.millennium.formalization.v1"
    assert decoded["targets"][0]["kind"] == "MILLENNIUM_PROBLEM_TARGET"
