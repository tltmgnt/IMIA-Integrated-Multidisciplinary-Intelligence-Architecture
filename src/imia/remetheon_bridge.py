"""Fail-closed intake adapter for REMETHEON agentic research reports.

This adapter accepts candidate packets as untrusted research artifacts. It does
not prove claims, execute model text, mutate the proof registry, or promote
claim states. The output is an IMIA intake bundle for human review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from typing import Any

SCHEMA = "imia.remetheon.intake.v1"
MAX_INPUT_BYTES = 2_000_000
MAX_TEXT = 12_000
_REQUIRED_FALSE_PACKET_FLAGS = (
    "proof_completed",
    "promoted_to_solution",
    "clay_prize_eligible",
    "formal_verification_completed",
    "independent_mathematical_review",
)


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_TEXT:
        raise ValueError(f"{field} must be a nonempty string of at most {MAX_TEXT} characters")
    return value.strip()


def _digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _safe_id(prefix: str, *parts: str) -> str:
    raw = ":".join(parts)
    slug = re.sub(r"[^a-zA-Z0-9_.-]+", "-", raw).strip("-")[:48] or "item"
    return f"{prefix}:{slug}:{hashlib.sha256(raw.encode()).hexdigest()[:12]}"


def ingest_report(report: Any) -> dict[str, Any]:
    """Validate a REMETHEON report and map its latest candidate into IMIA intake.

    Only the documented, non-certified report contract is accepted. All model
    text remains data. The result is intentionally not a ProofRegistry write.
    """
    if type(report) is not dict:
        raise ValueError("report must be a JSON object")
    if report.get("schema_version") != "1.0.0":
        raise ValueError("unsupported REMETHEON report schema")
    if report.get("certification") != "NOT_CERTIFIED":
        raise ValueError("REMETHEON report must remain NOT_CERTIFIED")
    if report.get("proof_promotion") != "NONE":
        raise ValueError("proof promotion must be NONE")
    if report.get("human_review_required") is not True:
        raise ValueError("human review must be required")
    if report.get("automatic_merge_or_claim_promotion") is not False:
        raise ValueError("automatic merge and claim promotion must be disabled")
    source_hashes = report.get("source_sha256")
    if type(source_hashes) is not dict or not source_hashes:
        raise ValueError("source_sha256 must be a nonempty source-hash map")
    for name, digest in source_hashes.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("source hash names must be nonempty strings")
        if (not isinstance(digest, str) or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest.lower())):
            raise ValueError(f"invalid SHA-256 for source {name}")

    tracks = report.get("selected_tracks")
    packets = report.get("packets")
    if type(tracks) is not list or not tracks or any(
        not isinstance(track, str) or not track.strip() for track in tracks
    ):
        raise ValueError("selected_tracks must be a nonempty list of names")
    if type(packets) is not list or len(packets) != len(tracks):
        raise ValueError("one research packet is required per selected track")

    intake_packets = []
    seen_tracks: set[str] = set()
    for packet in packets:
        if type(packet) is not dict:
            raise ValueError("each packet must be an object")
        track = _text(packet.get("model_key"), "packet.model_key")
        if track not in tracks or track in seen_tracks:
            raise ValueError("packet track is unknown, duplicated, or mismatched")
        seen_tracks.add(track)
        if packet.get("certification") != "NOT_CERTIFIED":
            raise ValueError(f"{track}: packet must remain NOT_CERTIFIED")
        for flag in _REQUIRED_FALSE_PACKET_FLAGS:
            if packet.get(flag) is not False:
                raise ValueError(f"{track}: {flag} must be false")
        claim_ref = _text(packet.get("traceable_claim_id"), "traceable_claim_id")
        focus = packet.get("research_focus")
        if type(focus) is not dict:
            raise ValueError(f"{track}: research_focus must be an object")
        route_id = _text(focus.get("route_id"), "research_focus.route_id")
        quantifiers = _text(focus.get("quantifiers"), "research_focus.quantifiers")
        target = _text(packet.get("target_statement"), "target_statement")
        missing_bridge = _text(packet.get("mathematical_gap"), "mathematical_gap")
        official_source = _text(packet.get("official_source"), "official_source")
        if not official_source.startswith("https://"):
            raise ValueError(f"{track}: official_source must use HTTPS")

        iterations = packet.get("iterations")
        if type(iterations) is not list or not 1 <= len(iterations) <= 3:
            raise ValueError(f"{track}: expected one to three research iterations")
        latest = iterations[-1]
        if type(latest) is not dict:
            raise ValueError(f"{track}: latest iteration must be an object")
        for flag in (
            "model_statement_is_verified", "formal_proof_checked",
            "falsification_plan_executed", "expert_review_performed",
        ):
            if latest.get(flag) is not False:
                raise ValueError(f"{track}: {flag} must be false")
        proposal = latest.get("proposal")
        skeptic = latest.get("skeptic")
        reviewer = latest.get("reviewer")
        if any(type(item) is not dict for item in (proposal, skeptic, reviewer)):
            raise ValueError(f"{track}: proposal, skeptic and reviewer records are required")
        lemma = _text(proposal.get("lemma_statement"), "proposal.lemma_statement")
        assumptions_text = _text(proposal.get("assumptions"), "proposal.assumptions")
        argument = _text(proposal.get("argument_attempt"), "proposal.argument_attempt")
        bridge_status = _text(proposal.get("clay_bridge_status"), "proposal.clay_bridge_status")
        if claim_ref not in lemma or not bridge_status.startswith("UNPROVEN:"):
            raise ValueError(f"{track}: candidate is not tied to an explicitly unproven claim")
        skeptic_gap = _text(skeptic.get("identified_gap"), "skeptic.identified_gap")
        skeptic_verdict = _text(skeptic.get("verdict"), "skeptic.verdict")
        reviewer_verdict = _text(reviewer.get("verdict"), "reviewer.verdict")
        reviewer_reason = _text(reviewer.get("reason"), "reviewer.reason")
        next_action = _text(packet.get("next_review_action"), "next_review_action")

        provenance = {
            "system": "REMETHEON-AI",
            "track": track,
            "claim_ref": claim_ref,
            "route_id": route_id,
            "report_sha256": _digest(report),
            "source_sha256": dict(sorted(source_hashes.items())),
            "official_source": official_source,
            "intake_status": "UNVERIFIED_CANDIDATE",
        }
        claim_id = _safe_id("remetheon-claim", track, claim_ref, route_id)
        assumption_id = _safe_id("remetheon-assumption", track, claim_ref, route_id)
        intake_packets.append({
            "track": track,
            "claim": {
                "id": claim_id,
                "statement": lemma,
                "status": "PROPOSED",
                "evidence_ids": [],
                "provenance": [json.dumps(provenance, sort_keys=True)],
            },
            "assumption": {
                "id": assumption_id,
                "statement": assumptions_text,
                "status": "ACTIVE",
                "provenance": [json.dumps(provenance, sort_keys=True)],
            },
            "research_context": {
                "target_statement": target,
                "quantifier_scope_to_review": quantifiers,
                "unresolved_global_bridge": missing_bridge,
                "argument_attempt_unverified": argument,
                "adversarial_gap": skeptic_gap,
                "skeptic_verdict": skeptic_verdict,
                "reviewer_verdict": reviewer_verdict,
                "reviewer_reason": reviewer_reason,
                "next_human_action": next_action,
            },
            "acceptance": {
                "claim_status": "PROPOSED",
                "formal_check_status": "FORMAL_CHECK_NOT_RUN",
                "human_review_required": True,
                "automatic_promotion": False,
                "millennium_problem_solved": False,
            },
        })
    if seen_tracks != set(tracks):
        raise ValueError("selected track list and packet tracks differ")

    return {
        "schema": SCHEMA,
        "source_system": "REMETHEON-AI",
        "source_report_sha256": _digest(report),
        "intake_status": "UNVERIFIED_CANDIDATES_PENDING_HUMAN_REVIEW",
        "proof_registry_mutated": False,
        "formal_verification_performed": False,
        "claims_promoted": False,
        "packets": intake_packets,
        "limitations": [
            "Candidate text is untrusted research data, not a theorem or proof.",
            "Assumptions are captured as one verbatim assumption record pending decomposition and review.",
            "No Lean, Mathlib, Coq, or other kernel check is performed by this adapter.",
            "No proof-registry persistence or claim-state promotion occurs.",
            "Finite computations and model-generated arguments do not establish a Millennium problem.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="REMETHEON agentic report JSON")
    parser.add_argument("--output", type=Path, help="write validated IMIA intake JSON")
    args = parser.parse_args()
    if args.input.stat().st_size > MAX_INPUT_BYTES:
        raise SystemExit("input report exceeds size limit")
    report = json.loads(args.input.read_text(encoding="utf-8"))
    result = ingest_report(report)
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
