"""Evidence-first intake records for public Millennium proof announcements.

These records capture what was announced and what still needs review. They do
not adjudicate correctness, establish full statement equivalence, or promote
any problem to solved.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

SCHEMA = "imia.millennium.claim-intake.v1"
ARTIFACT_STATES = {"NOT_INGESTED", "INGESTED_UNVERIFIED", "HASHED", "REVIEWED"}
REVIEW_STATES = {"NOT_STARTED", "IN_PROGRESS", "OBJECTION_RAISED", "NO_FATAL_OBJECTION", "ACCEPTED_BY_REVIEWERS", "REJECTED"}
REPRODUCTION_STATES = {"NOT_RUN", "IN_PROGRESS", "REPRODUCED", "FAILED", "INCONCLUSIVE"}

# This is a dated intake seed, not a live Clay status feed. URLs point to
# announcement/primary-source locations; missing manuscript or Lean URLs
# remain null rather than being guessed.
_SEEDS: tuple[dict[str, Any], ...] = (
    {
        "claim_id": "claim-riemann-2026-11-20",
        "problem_id": "riemann-hypothesis",
        "announcing_party": "Levent Alpöge",
        "announcement_date": "2026-11-20",
        "announcement_source": "https://www.claymath.org/news/millennium-prize-problems-update/",
        "announcement_summary": "CMI reports an announcement that a proof of the Riemann Hypothesis had been found and formally verified.",
        "claimed_scope": "The Riemann Hypothesis as stated in the Clay Millennium problem.",
        "scope_caveats": [
            "The public CMI update describes the announcement and a continuing path toward rigorous human understanding.",
            "The exact manuscript, formal statement, Lean source revision, dependency closure, and independent review artifacts have not been ingested into this record.",
        ],
        "source_urls": [
            "https://www.claymath.org/news/millennium-prize-problems-update/",
            "https://www.claymath.org/millennium/riemann-hypothesis/",
        ],
        "artifacts": [],
        "artifact_state": "NOT_INGESTED",
        "independent_review_state": "NOT_STARTED",
        "reproduction_state": "NOT_RUN",
        "cmi_prize_acceptance": "NOT_RECORDED",
        "solution_claim": False,
    },
    {
        "claim_id": "claim-navier-stokes-2026-09-08-openai",
        "problem_id": "navier-stokes",
        "announcing_party": "OpenAI",
        "announcement_date": "2026-09-08",
        "announcement_source": "https://openai.com/index/navier-stokes-solution/",
        "announcement_summary": "OpenAI states that its internal system produced an analytical proof and Lean formalization of finite-time singularity formation for a three-dimensional incompressible Navier-Stokes setting.",
        "claimed_scope": "OpenAI states that its result resolves the Clay problem via cases C and D of the official formulation.",
        "scope_caveats": [
            "The written claim, exact Clay cases, hypotheses, forcing conditions, initial data, and quantifiers must be compared line-by-line with the official problem statement.",
            "A Lean proof checks the encoded proposition; it does not alone establish that the proposition matches the full Clay problem.",
            "CMI's 11 September 2026 statement acknowledged the announcement and called for analysis and interrogation; this is not prize acceptance.",
        ],
        "source_urls": [
            "https://openai.com/index/navier-stokes-solution/",
            "https://www.claymath.org/news/navier-stokes-announcement/",
            "https://www.claymath.org/millennium/Navier-Stokes-Equation/",
        ],
        "artifacts": [],
        "artifact_state": "NOT_INGESTED",
        "independent_review_state": "NOT_STARTED",
        "reproduction_state": "NOT_RUN",
        "cmi_prize_acceptance": "NOT_RECORDED",
        "solution_claim": False,
    },
    {
        "claim_id": "claim-bsd-2026-12-19-openai",
        "problem_id": "birch-swinnerton-dyer",
        "announcing_party": "OpenAI",
        "announcement_date": "2026-12-19",
        "announcement_source": "https://github.com/openai/math/tree/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026",
        "announcement_summary": "OpenAI's public preprint states the rank equality for every elliptic curve over Q.",
        "claimed_scope": "Rank equality for elliptic curves over Q; OpenAI's repository describes the work as addressing the BSD rank conjecture.",
        "scope_caveats": [
            "The repository README explicitly says the rank equality leaves the leading coefficient undetermined in general.",
            "The full BSD leading-term formula and the rank equality are not interchangeable; compare the submitted result against the exact Clay formulation.",
            "The manuscript and Lean artifacts are publicly linked by the repository, but have not yet been ingested, hashed, dependency-audited, or independently reproduced by this IMIA intake.",
            "No CMI response to this announcement is recorded in this intake snapshot.",
        ],
        "source_urls": [
            "https://github.com/openai/math/tree/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026",
            "https://github.com/openai/math/blob/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026/README.md",
            "https://www.claymath.org/millennium/birch-and-swinnerton-dyer-conjecture/",
        ],
        "artifacts": [
            {
                "artifact_id": "bsd-openai-readme",
                "kind": "repository_readme",
                "url": "https://github.com/openai/math/blob/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026/README.md",
                "version_or_commit": None,
                "sha256": None,
                "ingestion_state": "NOT_INGESTED",
            },
            {
                "artifact_id": "bsd-openai-paper",
                "kind": "manuscript_pdf",
                "url": "https://github.com/openai/math/blob/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026/paper.pdf",
                "version_or_commit": None,
                "sha256": None,
                "ingestion_state": "NOT_INGESTED",
            },
        ],
        "artifact_state": "NOT_INGESTED",
        "independent_review_state": "NOT_STARTED",
        "reproduction_state": "NOT_RUN",
        "cmi_prize_acceptance": "NOT_RECORDED",
        "solution_claim": False,
    },
)


def list_claim_intakes() -> tuple[dict[str, Any], ...]:
    """Return defensive copies in stable claim-ID order."""
    return tuple(deepcopy(item) for item in sorted(_SEEDS, key=lambda x: x["claim_id"]))


def get_claim_intake(claim_id: str) -> dict[str, Any]:
    for item in _SEEDS:
        if item["claim_id"] == claim_id:
            return deepcopy(item)
    raise KeyError(f"unknown Millennium claim intake: {claim_id}")


def validate_claim_intake(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if record.get("schema", SCHEMA) != SCHEMA:
        errors.append("unsupported claim intake schema")
    for key in ("claim_id", "problem_id", "announcing_party", "announcement_date", "announcement_source", "claimed_scope"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            errors.append(f"missing required field: {key}")
    if record.get("artifact_state") not in ARTIFACT_STATES:
        errors.append("invalid artifact_state")
    if record.get("independent_review_state") not in REVIEW_STATES:
        errors.append("invalid independent_review_state")
    if record.get("reproduction_state") not in REPRODUCTION_STATES:
        errors.append("invalid reproduction_state")
    if record.get("solution_claim") is not False:
        errors.append("solution_claim must remain false in intake")
    if record.get("cmi_prize_acceptance") != "NOT_RECORDED":
        errors.append("CMI prize acceptance must remain NOT_RECORDED in intake")
    artifact_ids: set[str] = set()
    for artifact in record.get("artifacts", []):
        artifact_id = artifact.get("artifact_id")
        if not artifact_id or artifact_id in artifact_ids:
            errors.append(f"missing or duplicate artifact_id: {artifact_id!r}")
        artifact_ids.add(artifact_id)
        if artifact.get("ingestion_state") not in ARTIFACT_STATES:
            errors.append(f"invalid ingestion_state for artifact {artifact_id}")
        digest = artifact.get("sha256")
        if digest is not None and (
            len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest.lower())
        ):
            errors.append(f"invalid SHA-256 for artifact {artifact_id}")
    return errors


def record_artifact(
    record: dict[str, Any],
    *,
    artifact_id: str,
    kind: str,
    url: str,
    version_or_commit: str,
    sha256: str,
) -> None:
    """Attach an artifact only when its exact revision and content hash are known."""
    if not all(value.strip() for value in (artifact_id, kind, url, version_or_commit, sha256)):
        raise ValueError("artifact identity, URL, version/commit, and SHA-256 are required")
    if len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256.lower()):
        raise ValueError("sha256 must be 64 hexadecimal characters")
    if any(item["artifact_id"] == artifact_id for item in record.get("artifacts", [])):
        raise ValueError(f"duplicate artifact_id: {artifact_id}")
    record.setdefault("artifacts", []).append({
        "artifact_id": artifact_id,
        "kind": kind,
        "url": url,
        "version_or_commit": version_or_commit,
        "sha256": sha256.lower(),
        "ingestion_state": "HASHED",
    })
    record["artifact_state"] = "HASHED"


def record_review(record: dict[str, Any], *, reviewer: str, outcome: str, report_url: str) -> None:
    if not reviewer.strip() or not report_url.strip():
        raise ValueError("reviewer and review report URL are required")
    if outcome not in REVIEW_STATES - {"NOT_STARTED", "IN_PROGRESS"}:
        raise ValueError(f"invalid completed review outcome: {outcome}")
    record.setdefault("reviews", []).append({
        "reviewer": reviewer,
        "outcome": outcome,
        "report_url": report_url,
    })
    record["independent_review_state"] = outcome


def record_reproduction(record: dict[str, Any], *, outcome: str, environment: str, report_url: str) -> None:
    if outcome not in REPRODUCTION_STATES - {"NOT_RUN", "IN_PROGRESS"}:
        raise ValueError(f"invalid reproduction outcome: {outcome}")
    if not environment.strip() or not report_url.strip():
        raise ValueError("reproduction environment and report URL are required")
    record.setdefault("reproductions", []).append({
        "outcome": outcome,
        "environment": environment,
        "report_url": report_url,
    })
    record["reproduction_state"] = outcome


def claim_intake_snapshot() -> dict[str, Any]:
    records = list_claim_intakes()
    return {
        "schema": SCHEMA,
        "snapshot_date": "2026-12-21",
        "records": list(records),
        "safeguards": [
            "An announcement is not independent mathematical verification or Clay prize acceptance.",
            "A formal proof checks only its encoded statement and declared foundations.",
            "The written claim must be mapped to the exact official problem statement and quantifiers.",
            "Artifact URLs are not ingested evidence until a version/commit and SHA-256 are recorded.",
            "Independent review and reproduction are separate gates.",
            "No intake operation automatically promotes a Millennium problem to solved.",
        ],
    }
