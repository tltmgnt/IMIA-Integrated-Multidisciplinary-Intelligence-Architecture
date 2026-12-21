"""Source provenance register for the six open Clay Millennium problems.

A located official PDF is not the same as a reviewed/frozen formal statement.
This module records authoritative source locations and enforces that distinction.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class OfficialProblemSource:
    problem_id: str
    title: str
    author: str
    clay_problem_page: str
    official_description_url: str
    source_kind: str
    source_status: str = "OFFICIAL_PDF_LOCATED_NOT_SNAPSHOTTED"
    local_snapshot_path: str | None = None
    sha256: str | None = None
    reviewed_by: str | None = None
    review_record: str | None = None


SOURCES: tuple[OfficialProblemSource, ...] = (
    OfficialProblemSource(
        "riemann-hypothesis", "Riemann Hypothesis", "Enrico Bombieri",
        "https://www.claymath.org/millennium/Riemann-Hypothesis/",
        "https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf",
        "Clay official problem description PDF",
    ),
    OfficialProblemSource(
        "navier-stokes", "Navier-Stokes Equation", "Charles L. Fefferman",
        "https://www.claymath.org/millennium/Navier-Stokes-Equation/",
        "https://www.claymath.org/wp-content/uploads/2022/06/navierstokes.pdf",
        "Clay official problem description PDF",
    ),
    OfficialProblemSource(
        "yang-mills-mass-gap", "Yang-Mills & the Mass Gap",
        "Arthur Jaffe and Edward Witten",
        "https://www.claymath.org/millennium/yang-mills-the-maths-gap/",
        "https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf",
        "Clay official problem description PDF",
    ),
    OfficialProblemSource(
        "hodge-conjecture", "Hodge Conjecture", "Pierre Deligne",
        "https://www.claymath.org/millennium/hodge-conjecture/",
        "https://www.claymath.org/wp-content/uploads/2022/06/hodge.pdf",
        "Clay official problem description PDF",
    ),
    OfficialProblemSource(
        "birch-swinnerton-dyer", "Birch and Swinnerton-Dyer Conjecture",
        "Andrew Wiles",
        "https://www.claymath.org/millennium/birch-and-swinnerton-dyer-conjecture/",
        "https://www.claymath.org/wp-content/uploads/2022/05/birchswin.pdf",
        "Clay official problem description PDF",
    ),
    OfficialProblemSource(
        "p-vs-np", "P vs NP", "Stephen Cook",
        "https://www.claymath.org/millennium/p-vs-np/",
        "https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf",
        "Clay official problem description PDF",
    ),
)

EXPECTED_IDS = {
    "riemann-hypothesis",
    "navier-stokes",
    "yang-mills-mass-gap",
    "hodge-conjecture",
    "birch-swinnerton-dyer",
    "p-vs-np",
}


def validate_source_register(
    sources: tuple[OfficialProblemSource, ...] = SOURCES,
) -> list[str]:
    errors: list[str] = []
    ids = [source.problem_id for source in sources]
    if len(ids) != len(set(ids)):
        errors.append("problem source IDs must be unique")
    if set(ids) != EXPECTED_IDS:
        errors.append("source register must cover exactly the six open Clay problems")
    for source in sources:
        if not source.title.strip() or not source.author.strip():
            errors.append(f"missing title or author: {source.problem_id}")
        if not source.clay_problem_page.startswith("https://www.claymath.org/millennium/"):
            errors.append(f"non-Clay problem page: {source.problem_id}")
        if not source.official_description_url.startswith("https://www.claymath.org/wp-content/uploads/"):
            errors.append(f"non-Clay official description: {source.problem_id}")
        if source.source_status == "SOURCE_REVIEWED":
            if not source.local_snapshot_path or not source.sha256:
                errors.append(f"reviewed source requires snapshot path and SHA-256: {source.problem_id}")
            if not source.reviewed_by or not source.review_record:
                errors.append(f"reviewed source requires reviewer and review record: {source.problem_id}")
        elif source.source_status != "OFFICIAL_PDF_LOCATED_NOT_SNAPSHOTTED":
            errors.append(f"unsupported source status: {source.problem_id}")
        if source.sha256 is not None and (
            len(source.sha256) != 64
            or any(char not in "0123456789abcdef" for char in source.sha256.lower())
        ):
            errors.append(f"invalid SHA-256: {source.problem_id}")
    return errors


def list_sources() -> tuple[OfficialProblemSource, ...]:
    return SOURCES


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m imia.millennium_sources")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    errors = validate_source_register()
    if args.check:
        if errors:
            raise SystemExit("\n".join(errors))
        print("PASS: six unique Clay official-description source records")
    else:
        print(json.dumps([asdict(item) for item in SOURCES], indent=2))


if __name__ == "__main__":
    main()
