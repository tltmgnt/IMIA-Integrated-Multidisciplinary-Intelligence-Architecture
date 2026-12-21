"""Deterministic checks for a deliberately narrow class of scientific claims."""
from dataclasses import dataclass
from fractions import Fraction
import re


@dataclass(frozen=True)
class CheckResult:
    claim_id: str
    verdict: str
    rationale: str
    method: str = "rational-equality-v1"


def _rational(value):
    if not isinstance(value, str) or not re.fullmatch(r"[+-]?[0-9]{1,12}(?:/[0-9]{1,12})?", value):
        raise ValueError("expected bounded integer or fraction")
    try:
        return Fraction(value)
    except ZeroDivisionError as exc:
        raise ValueError("zero denominator") from exc


def check_equality(claim_id, left, right):
    """Compare two exact rational literals; not a general theorem prover."""
    if not isinstance(claim_id, str) or not claim_id.strip():
        raise ValueError("claim ID required")
    try:
        a, b = _rational(left), _rational(right)
    except ValueError:
        return CheckResult(claim_id, "inconclusive", "Unsupported or invalid rational literal")
    if a == b:
        return CheckResult(claim_id, "supported", f"Both sides equal {a}")
    return CheckResult(claim_id, "contradicted", f"Exact values differ: {a} versus {b}")


def evaluate_cases(cases):
    """Score against caller-supplied reference verdicts, not scientific truth."""
    results = []
    seen = set()
    for case in cases:
        claim_id = case["claim_id"]
        if claim_id in seen:
            raise ValueError("duplicate claim ID")
        seen.add(claim_id)
        expected = case["expected"]
        if expected not in {"supported", "contradicted", "inconclusive"}:
            raise ValueError("invalid reference verdict")
        result = check_equality(claim_id, case["left"], case["right"])
        results.append({"claim_id": claim_id, "verdict": result.verdict,
                        "expected": expected, "correct": result.verdict == expected})
    return {"cases": results, "accuracy": sum(r["correct"] for r in results) / len(results)
            if results else None}
