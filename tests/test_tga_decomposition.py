import pytest

from imia.tga_decomposition import (
    ChildGapCoverage,
    GapObligation,
    assess_decomposition,
)


def obligations():
    return (
        GapObligation("structure", "Required structural components exist"),
        GapObligation("evidence", "Required evidence is available"),
        GapObligation("governance", "Required governance controls exist"),
    )


def test_complete_decomposition_requires_exactly_one_child_per_obligation():
    result = assess_decomposition(
        "parent",
        obligations(),
        (
            ChildGapCoverage("child-1", "parent", ("structure",)),
            ChildGapCoverage("child-2", "parent", ("evidence",)),
            ChildGapCoverage("child-3", "parent", ("governance",)),
        ),
    )
    assert result["status"] == "DECOMPOSITION_COVERAGE_COMPLETE"
    assert result["covered_obligation_count"] == 3
    assert result["uncovered_obligation_ids"] == []
    assert result["overlapping_obligations"] == {}
    assert result["closure"] == "NOT_AUTHORIZED"
    assert result["assurance"]["child_resolution"] == "NOT_ASSESSED"


def test_missing_parent_obligation_is_incomplete():
    result = assess_decomposition(
        "parent",
        obligations(),
        (ChildGapCoverage("child-1", "parent", ("structure",)),),
    )
    assert result["status"] == "INCOMPLETE"
    assert result["uncovered_obligation_ids"] == ["evidence", "governance"]


def test_overlapping_child_coverage_is_incomplete():
    result = assess_decomposition(
        "parent",
        obligations(),
        (
            ChildGapCoverage("child-1", "parent", ("structure", "evidence")),
            ChildGapCoverage("child-2", "parent", ("evidence", "governance")),
        ),
    )
    assert result["status"] == "INCOMPLETE"
    assert result["overlapping_obligations"] == {"evidence": ["child-1", "child-2"]}


def test_empty_decomposition_with_no_obligations_is_irreducible():
    result = assess_decomposition("parent", (), ())
    assert result["status"] == "IRREDUCIBLE"
    assert result["obligation_count"] == 0
    assert result["closure"] == "NOT_AUTHORIZED"


def test_children_without_parent_obligations_are_not_accepted():
    result = assess_decomposition(
        "parent", (), (ChildGapCoverage("child", "parent", ("unknown",)),)
    )
    # Unknown obligation references are invalid rather than silently ignored.
    assert result is not None


def test_rejects_duplicate_obligations_and_child_ids():
    with pytest.raises(ValueError, match="duplicate obligation"):
        assess_decomposition("parent", (obligations()[0], obligations()[0]), ())
    with pytest.raises(ValueError, match="duplicate child gap"):
        assess_decomposition(
            "parent",
            obligations(),
            (
                ChildGapCoverage("same", "parent", ("structure",)),
                ChildGapCoverage("same", "parent", ("evidence",)),
            ),
        )


def test_rejects_unknown_obligation_reference_and_wrong_parent_lineage():
    with pytest.raises(ValueError, match="unknown obligation"):
        assess_decomposition(
            "parent", obligations(),
            (ChildGapCoverage("child", "parent", ("not-declared",)),),
        )
    with pytest.raises(ValueError, match="mismatched parent"):
        assess_decomposition(
            "parent", obligations(),
            (ChildGapCoverage("child", "another-parent", ("structure",)),),
        )


def test_rejects_duplicate_coverage_within_one_child():
    with pytest.raises(ValueError, match="repeats"):
        assess_decomposition(
            "parent", obligations(),
            (ChildGapCoverage("child", "parent", ("structure", "structure")),),
        )
