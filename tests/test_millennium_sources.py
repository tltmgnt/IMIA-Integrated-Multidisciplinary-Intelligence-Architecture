from dataclasses import replace

from imia.millennium_sources import SOURCES, list_sources, validate_source_register


def test_official_source_register_covers_six_open_problems():
    assert len(list_sources()) == 6
    assert validate_source_register() == []
    assert all(item.source_status == "OFFICIAL_PDF_LOCATED_NOT_SNAPSHOTTED" for item in SOURCES)


def test_each_official_description_is_hosted_by_clay():
    assert all(
        item.clay_problem_page.startswith("https://www.claymath.org/")
        and item.official_description_url.startswith("https://www.claymath.org/")
        for item in SOURCES
    )


def test_source_cannot_be_marked_reviewed_without_snapshot_and_review_record():
    source = SOURCES[0]
    invalid = replace(source, source_status="SOURCE_REVIEWED")
    assert any("snapshot path and SHA-256" in error for error in validate_source_register((invalid,)))


def test_invalid_hash_is_rejected():
    source = replace(SOURCES[0], sha256="not-a-hash")
    assert any("invalid SHA-256" in error for error in validate_source_register((source,)))
