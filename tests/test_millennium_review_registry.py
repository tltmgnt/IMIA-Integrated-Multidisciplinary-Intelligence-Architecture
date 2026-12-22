from copy import deepcopy

import pytest

from imia.millennium_review_registry import (
    build_millennium_review_registry,
    millennium_review_report,
    validate_millennium_review_registry,
)
from imia.millennium_scope_comparator import SCOPE_FIELDS


def _scope(prefix):
    return {field: f"{prefix}:{field}" for field in SCOPE_FIELDS}


def test_default_registry_covers_all_six_and_is_explicitly_incomplete():
    registry = build_millennium_review_registry()
    assert registry["problem_count"] == 6
    assert registry["summary"]["structural_status_counts"] == {
        "MISMATCH": 0, "INCOMPLETE": 6, "STRUCTURALLY_ALIGNED": 0
    }
    assert registry["summary"]["all_solution_claims_false"] is True
    assert validate_millennium_review_registry(registry) == []
    assert all(len(item["outstanding_items"]) == 24 for item in registry["records"])


def test_registry_links_only_known_claim_intakes():
    registry = build_millennium_review_registry()
    linked = {item["problem_id"]: item["claim_id"] for item in registry["records"]}
    assert linked["riemann-hypothesis"] == "claim-riemann-2026-11-20"
    assert linked["navier-stokes"] == "claim-navier-stokes-2026-09-08-openai"
    assert linked["birch-swinnerton-dyer"] == "claim-bsd-2026-12-19-openai"
    assert linked["yang-mills-mass-gap"] is None
    assert linked["hodge-conjecture"] is None
    assert linked["p-vs-np"] is None


def test_supplied_scope_transcriptions_are_compared_but_not_verified():
    pid = "p-vs-np"
    scopes = {
        pid: {
            "official": _scope("official"),
            "manuscript": _scope("manuscript"),
            "lean": _scope("lean"),
        }
    }
    registry = build_millennium_review_registry(scopes)
    item = next(x for x in registry["records"] if x["problem_id"] == pid)
    assert item["transcription_state"] == "RESEARCHER_SUPPLIED_UNVERIFIED"
    assert item["comparison"]["structural_status"] == "MISMATCH"
    assert item["comparison"]["semantic_equivalence"] == "NOT_ASSESSED"
    assert item["solution_claim"] is False


def test_missing_fields_remain_incomplete_and_are_reported():
    partial = {field: "x" for field in SCOPE_FIELDS}
    del partial["hypotheses"]
    supplied = {
        "p-vs-np": {
            "official": partial,
            "manuscript": _scope("x"),
            "lean": _scope("x"),
        }
    }
    report = millennium_review_report(supplied)
    item = next(x for x in report["problems"] if x["problem_id"] == "p-vs-np")
    assert item["structural_status"] == "INCOMPLETE"
    assert item["outstanding_item_count"] > 0


def test_unknown_problem_and_missing_source_mapping_are_rejected():
    with pytest.raises(ValueError, match="unknown Millennium"):
        build_millennium_review_registry({"not-a-millennium-problem": {}})
    with pytest.raises(ValueError, match="exactly official"):
        build_millennium_review_registry({"p-vs-np": {"official": _scope("x")}})


def test_validation_rejects_any_solution_promotion():
    registry = build_millennium_review_registry()
    changed = deepcopy(registry)
    changed["records"][0]["solution_claim"] = True
    assert any("solution_claim" in error for error in validate_millennium_review_registry(changed))
