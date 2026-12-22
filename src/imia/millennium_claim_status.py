"""Snapshot of Clay-published status notes and public proof announcements.

This is a dated research-routing aid, not an independent proof assessment.
"""
from __future__ import annotations

STATUS_AS_OF = "2026-12-21"

_STATUS = (
    {
        "problem_id": "riemann-hypothesis",
        "cmi_page_label": "ACTIVE",
        "public_announcement": "CMI reports a proof announcement dated 2026-11-20.",
        "review_state": "ANNOUNCEMENT_UNDER_CMI_MONITORING",
        "source_urls": [
            "https://www.claymath.org/news/millennium-prize-problems-update/",
            "https://www.claymath.org/millennium/riemann-hypothesis/",
        ],
        "qualification": "CMI says it will monitor the path toward rigorous human understanding. This is not represented as prize acceptance or independent verification.",
    },
    {
        "problem_id": "navier-stokes",
        "cmi_page_label": "ACTIVE",
        "public_announcement": "CMI stated on 2026-09-11 that the problem had apparently been settled.",
        "review_state": "ANNOUNCEMENT_UNDER_CMI_MONITORING",
        "source_urls": [
            "https://www.claymath.org/year_type/2026/",
            "https://www.claymath.org/millennium/Navier-Stokes-Equation/",
        ],
        "qualification": "CMI called for the work to be analysed and interrogated. This is not represented as prize acceptance or independent verification.",
    },
    {
        "problem_id": "yang-mills-mass-gap",
        "cmi_page_label": "UNSOLVED",
        "public_announcement": None,
        "review_state": "NO_CMI_ANNOUNCEMENT_LOCATED_IN_SNAPSHOT",
        "source_urls": ["https://www.claymath.org/millennium/yang-mills-the-maths-gap/"],
        "qualification": "CMI's problem page describes the problem as unsolved.",
    },
    {
        "problem_id": "hodge-conjecture",
        "cmi_page_label": "UNSOLVED",
        "public_announcement": None,
        "review_state": "NO_CMI_ANNOUNCEMENT_LOCATED_IN_SNAPSHOT",
        "source_urls": ["https://www.claymath.org/millennium/hodge-conjecture/"],
        "qualification": "CMI's problem page describes the conjecture as unsolved.",
    },
    {
        "problem_id": "birch-swinnerton-dyer",
        "cmi_page_label": "UNSOLVED",
        "public_announcement": None,
        "review_state": "NO_CMI_ANNOUNCEMENT_LOCATED_IN_SNAPSHOT",
        "source_urls": ["https://www.claymath.org/millennium/birch-and-swinnerton-dyer-conjecture/"],
        "qualification": "CMI's problem page describes the conjecture as unsolved.",
    },
    {
        "problem_id": "p-vs-np",
        "cmi_page_label": "UNSOLVED",
        "public_announcement": None,
        "review_state": "NO_CMI_ANNOUNCEMENT_LOCATED_IN_SNAPSHOT",
        "source_urls": ["https://www.claymath.org/millennium/p-vs-np/"],
        "qualification": "CMI's problem page describes P vs NP as unsolved.",
    },
)


def list_status_records() -> tuple[dict[str, object], ...]:
    """Return defensive copies in stable problem order."""
    return tuple({**item, "source_urls": list(item["source_urls"])} for item in _STATUS)


def get_status_record(problem_id: str) -> dict[str, object]:
    for item in _STATUS:
        if item["problem_id"] == problem_id:
            return {**item, "source_urls": list(item["source_urls"])}
    raise KeyError(f"unknown Millennium problem: {problem_id}")


def status_snapshot() -> dict[str, object]:
    return {
        "schema": "imia.millennium.cmi-status.v1",
        "status_as_of": STATUS_AS_OF,
        "authority": "Clay Mathematics Institute",
        "records": list_status_records(),
        "safeguards": [
            "A public announcement is not independent proof verification or prize acceptance.",
            "CMI status pages and announcements may change; recheck before each research campaign.",
            "No announcement located in this dated snapshot is not proof that no private or unpublished claim exists.",
        ],
    }
