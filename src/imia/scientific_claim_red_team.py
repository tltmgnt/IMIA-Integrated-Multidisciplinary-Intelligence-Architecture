"""Milestone 37: deterministic adversarial campaigns for scientific claims.

This module plans and records challenges. It does not execute arbitrary attack
code, mutate ProofRegistry, or infer claim truth from bounded test survival.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Iterable, Mapping

ATTACK_CLASSES = frozenset({
    "ASSUMPTION_PERTURBATION",
    "AXIOM_POLICY_CHANGE",
    "COUNTEREXAMPLE_SEARCH",
    "ARTIFACT_MUTATION",
    "ALTERNATE_FORMALIZATION",
    "INDEPENDENT_REPRODUCTION",
    "DEPENDENCY_FRESHNESS",
})
OUTCOMES = frozenset({
    "CHALLENGE_PASSED",
    "CLAIM_REFUTED_WITHIN_DOMAIN",
    "ASSUMPTION_SENSITIVE",
    "AXIOM_POLICY_FAILURE",
    "REPRODUCTION_DISAGREEMENT",
    "INCONCLUSIVE",
    "NOT_EXECUTED",
})
EXECUTED_OUTCOMES = OUTCOMES - {"NOT_EXECUTED"}


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def create_red_team_campaign(
    *, campaign_id: str, claim_id: str, claim_statement: str,
    source_sha256: str, evidence_ids: Iterable[str],
    attack_classes: Iterable[str] = ATTACK_CLASSES,
    scope: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Create deterministic, replayable challenge specifications for a claim."""
    campaign_id = _required_text(campaign_id, "campaign_id")
    claim_id = _required_text(claim_id, "claim_id")
    claim_statement = _required_text(claim_statement, "claim_statement")
    if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(
        c not in "0123456789abcdef" for c in source_sha256.lower()
    ):
        raise ValueError("source_sha256 must be a SHA-256 hex digest")
    evidence = sorted(set(_required_text(x, "evidence_id") for x in evidence_ids))
    if not evidence:
        raise ValueError("at least one evidence_id is required")
    classes = sorted(set(attack_classes))
    if not classes or any(x not in ATTACK_CLASSES for x in classes):
        raise ValueError("attack_classes contains an unsupported class")
    if scope is not None and not isinstance(scope, Mapping):
        raise TypeError("scope must be a mapping")
    scope_value = dict(scope or {})
    challenges = []
    for index, attack_class in enumerate(classes, start=1):
        challenge_id = f"{campaign_id}:{index:02d}:{attack_class.lower()}"
        target = {
            "claim_id": claim_id,
            "claim_statement": claim_statement,
            "source_sha256": source_sha256,
            "evidence_ids": evidence,
            "scope": scope_value,
        }
        method = {
            "ASSUMPTION_PERTURBATION": "Remove or vary one declared assumption; compare entailment and domain.",
            "AXIOM_POLICY_CHANGE": "Re-evaluate dependencies under a stricter reviewed axiom allowlist.",
            "COUNTEREXAMPLE_SEARCH": "Search the declared finite or bounded domain for a counterexample.",
            "ARTIFACT_MUTATION": "Mutate a copy of the exact artifact and verify that integrity checks detect it.",
            "ALTERNATE_FORMALIZATION": "Encode the claim independently and compare definitions and obligations.",
            "INDEPENDENT_REPRODUCTION": "Challenge the result in a separately identified environment.",
            "DEPENDENCY_FRESHNESS": "Change a declared prerequisite or freshness record and inspect impact.",
        }[attack_class]
        challenge = {
            "challenge_id": challenge_id, "attack_class": attack_class,
            "target": target, "method": method,
            "expected_target": "claim_or_supporting_evidence",
            "execution_required": True,
            "bounded_scope": scope_value,
        }
        challenge["input_sha256"] = _digest(challenge)
        challenges.append(challenge)
    body = {
        "schema": "imia.scientific-claim-red-team-campaign/1.0",
        "campaign_id": campaign_id, "claim_id": claim_id,
        "claim_statement": claim_statement, "source_sha256": source_sha256,
        "evidence_ids": evidence, "scope": scope_value,
        "challenges": challenges,
        "policy": {
            "bounded_counterexample_is_not_general_refutation": True,
            "challenge_survival_is_not_proof_of_truth": True,
            "no_automatic_claim_transition": True,
            "reviewer_governed_tectx_decision_required": True,
        },
    }
    body["campaign_sha256"] = _digest(body)
    return body


def record_challenge_result(
    campaign: Mapping[str, Any], *, challenge_id: str, outcome: str,
    execution_record: Mapping[str, Any] | None = None,
    evidence_refs: Iterable[str] = (), domain_description: str | None = None,
) -> dict[str, Any]:
    """Attach a result to a planned challenge; NOT_EXECUTED is explicit."""
    if not isinstance(campaign, Mapping) or campaign.get("schema") != "imia.scientific-claim-red-team-campaign/1.0":
        raise ValueError("unsupported campaign")
    supplied = campaign.get("campaign_sha256")
    body = {k: v for k, v in campaign.items() if k != "campaign_sha256"}
    if not isinstance(supplied, str) or _digest(body) != supplied:
        raise ValueError("campaign digest mismatch")
    challenge = next((x for x in campaign.get("challenges", [])
                      if x.get("challenge_id") == challenge_id), None)
    if challenge is None:
        raise ValueError("unknown challenge_id")
    if outcome not in OUTCOMES:
        raise ValueError("unsupported challenge outcome")
    if outcome == "NOT_EXECUTED":
        if execution_record is not None:
            raise ValueError("NOT_EXECUTED cannot contain an execution record")
        record = None
    else:
        if not isinstance(execution_record, Mapping) or not execution_record:
            raise ValueError("executed outcomes require an execution_record")
        record = dict(execution_record)
        for field in ("executor_id", "method_version", "completed_at"):
            _required_text(record.get(field), f"execution_record.{field}")
    refs = sorted(set(_required_text(x, "evidence_ref") for x in evidence_refs))
    if outcome != "NOT_EXECUTED" and not refs:
        raise ValueError("executed outcomes require at least one evidence_ref")
    if outcome == "CLAIM_REFUTED_WITHIN_DOMAIN":
        _required_text(domain_description, "domain_description")
    result = {
        "schema": "imia.scientific-claim-red-team-result/1.0",
        "campaign_id": campaign["campaign_id"], "claim_id": campaign["claim_id"],
        "challenge_id": challenge_id, "attack_class": challenge["attack_class"],
        "input_sha256": challenge["input_sha256"], "outcome": outcome,
        "execution_record": record, "evidence_refs": refs,
        "domain_description": domain_description,
        "interpretation": (
            "Counterexample found only within the declared domain; general refutation is not established."
            if outcome == "CLAIM_REFUTED_WITHIN_DOMAIN" else
            "No claim-state change is implied; reviewer assessment is required."
        ),
    }
    result["result_sha256"] = _digest(result)
    return result


def compile_red_team_report(
    campaign: Mapping[str, Any], results: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compile deterministic coverage and unresolved-challenge report."""
    if not isinstance(campaign, Mapping) or campaign.get("schema") != "imia.scientific-claim-red-team-campaign/1.0":
        raise ValueError("unsupported campaign")
    body = {k: v for k, v in campaign.items() if k != "campaign_sha256"}
    if campaign.get("campaign_sha256") != _digest(body):
        raise ValueError("campaign digest mismatch")
    planned = {x["challenge_id"]: x for x in campaign["challenges"]}
    recorded: dict[str, Mapping[str, Any]] = {}
    for item in results:
        if not isinstance(item, Mapping) or item.get("campaign_id") != campaign["campaign_id"]:
            raise ValueError("result belongs to a different campaign")
        challenge_id = item.get("challenge_id")
        if challenge_id not in planned or challenge_id in recorded:
            raise ValueError("unknown or duplicate challenge result")
        result_body = {k: v for k, v in item.items() if k != "result_sha256"}
        if item.get("result_sha256") != _digest(result_body):
            raise ValueError("result digest mismatch")
        if item.get("input_sha256") != planned[challenge_id]["input_sha256"]:
            raise ValueError("result input digest does not match planned challenge")
        recorded[challenge_id] = item
    rows = []
    for challenge_id in sorted(planned):
        result = recorded.get(challenge_id)
        rows.append({
            "challenge_id": challenge_id,
            "attack_class": planned[challenge_id]["attack_class"],
            "outcome": result["outcome"] if result else "NOT_EXECUTED",
            "result_sha256": result.get("result_sha256") if result else None,
            "evidence_refs": list(result.get("evidence_refs", [])) if result else [],
        })
    counts = {outcome: sum(row["outcome"] == outcome for row in rows) for outcome in sorted(OUTCOMES)}
    untested = [row["challenge_id"] for row in rows if row["outcome"] == "NOT_EXECUTED"]
    adverse = [row["challenge_id"] for row in rows if row["outcome"] in {
        "CLAIM_REFUTED_WITHIN_DOMAIN", "ASSUMPTION_SENSITIVE",
        "AXIOM_POLICY_FAILURE", "REPRODUCTION_DISAGREEMENT",
    }]
    report = {
        "schema": "imia.scientific-claim-red-team-report/1.0",
        "campaign_id": campaign["campaign_id"], "claim_id": campaign["claim_id"],
        "campaign_sha256": campaign["campaign_sha256"],
        "challenge_count": len(rows), "executed_count": len(rows) - len(untested),
        "coverage_ratio": (len(rows) - len(untested)) / len(rows) if rows else 0.0,
        "outcome_counts": counts, "challenge_results": rows,
        "untested_challenges": untested, "adverse_findings": adverse,
        "review_required": True, "claim_state_changed": False,
        "tectx_recommendation": "FURTHER_TESTING" if untested or adverse else "UNDER_REVIEW",
        "limitations": [
            "Coverage measures planned challenge execution, not completeness of the attack space.",
            "A bounded counterexample does not establish unrestricted mathematical refutation.",
            "Challenge survival does not prove the claim true.",
            "Execution records and evidence references require external trust and provenance validation.",
        ],
    }
    report["report_sha256"] = _digest(report)
    return report
