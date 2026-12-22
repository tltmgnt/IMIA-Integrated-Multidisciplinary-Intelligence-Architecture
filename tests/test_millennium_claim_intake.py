from copy import deepcopy

import pytest

from imia.millennium_claim_intake import (
    ARTIFACT_STATES,
    get_claim_intake,
    list_claim_intakes,
    record_artifact,
    record_reproduction,
    record_review,
    validate_claim_intake,
)


def test_intake_covers_rh_navier_stokes_and_new_bsd_announcement():
    records = list_claim_intakes()
    assert {item["problem_id"] for item in records} == {
        "riemann-hypothesis", "navier-stokes", "birch-swinnerton-dyer"
    }
    assert all(item["solution_claim"] is False for item in records)
    assert all(item["artifact_state"] == "NOT_INGESTED" for item in records)


def test_bsd_intake_preserves_rank_vs_full_formula_scope_caveat():
    record = get_claim_intake("claim-bsd-2026-12-19-openai")
    assert any("leading coefficient undetermined" in x for x in record["scope_caveats"])
    assert record["cmi_prize_acceptance"] == "NOT_RECORDED"


def test_rh_and_ns_are_not_automatically_marked_verified():
    for claim_id in (
        "claim-riemann-2026-11-20",
        "claim-navier-stokes-2026-09-08-openai",
    ):
        record = get_claim_intake(claim_id)
        assert record["independent_review_state"] == "NOT_STARTED"
        assert record["reproduction_state"] == "NOT_RUN"


def test_artifact_hash_requires_exact_sha_and_version():
    record = get_claim_intake("claim-bsd-2026-12-19-openai")
    with pytest.raises(ValueError):
        record_artifact(
            record, artifact_id="bad", kind="pdf", url="https://example.org/p.pdf",
            version_or_commit="", sha256="a" * 64,
        )
    record_artifact(
        record, artifact_id="paper-v1", kind="manuscript_pdf",
        url="https://example.org/p.pdf", version_or_commit="commit:abc123",
        sha256="a" * 64,
    )
    assert record["artifact_state"] == "HASHED"
    assert validate_claim_intake(record) == []


def test_review_and_reproduction_require_report_provenance():
    record = get_claim_intake("claim-riemann-2026-11-20")
    record_review(record, reviewer="Reviewer A", outcome="OBJECTION_RAISED", report_url="https://example.org/review")
    record_reproduction(record, outcome="INCONCLUSIVE", environment="Lean 4.x; pinned dependencies", report_url="https://example.org/repro")
    assert record["independent_review_state"] == "OBJECTION_RAISED"
    assert record["reproduction_state"] == "INCONCLUSIVE"


def test_solution_claim_promotion_is_rejected():
    record = get_claim_intake("claim-riemann-2026-11-20")
    record["solution_claim"] = True
    assert "solution_claim must remain false in intake" in validate_claim_intake(record)


def test_unknown_claim_fails_closed():
    with pytest.raises(KeyError):
        get_claim_intake("unknown")


def test_records_are_defensive_copies():
    first = list_claim_intakes()
    first[0]["source_urls"].append("https://example.org")
    assert "https://example.org" not in list_claim_intakes()[0]["source_urls"]
