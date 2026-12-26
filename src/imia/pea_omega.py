"""PEA-Ω measurement adapter for explicit TGA-Ω∞ reports."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from imia.evidence import EvidenceRecord

SCHEMA = "imia.pea.measurement.v1"
TGA_SCHEMA = "imia.tga.recursive-analysis.v1"
DIMENSIONS = ("structural", "connectivity", "constraint", "evidence",
              "descriptive_invariant", "dynamic", "causal")


def _digest(value: Mapping[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _probability(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("probability must be numeric")
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("probability must be finite and between 0 and 1")
    return value


def _outcome(value: Any) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int) and value in (0, 1):
        return value
    raise ValueError("outcome must be boolean or integer 0/1")


def _wilson(successes: int, count: int, z: float = 1.959963984540054):
    if count <= 0:
        return None
    p = successes / count
    denominator = 1 + z * z / count
    center = (p + z * z / (2 * count)) / denominator
    radius = z * math.sqrt(p * (1 - p) / count + z * z / (4 * count * count)) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def calibration_metrics(cases: Sequence[Mapping[str, Any]], bins: int = 10) -> dict:
    """Compute Brier score and equal-width ECE; intervals are per-bin outcome intervals."""
    if not isinstance(bins, int) or isinstance(bins, bool) or not 1 <= bins <= 1000:
        raise ValueError("bins must be an integer between 1 and 1000")
    if not cases:
        return {"status": "NOT_PROVIDED", "sample_count": 0}
    if len(cases) < 2:
        raise ValueError("at least two calibration cases are required")
    pairs = []
    for case in cases:
        if not isinstance(case, Mapping):
            raise TypeError("each calibration case must be a mapping")
        pairs.append((_probability(case.get("probability")), _outcome(case.get("outcome"))))
    n = len(pairs)
    brier = sum((p-y)**2 for p, y in pairs) / n
    groups = [[] for _ in range(bins)]
    for p, y in pairs:
        groups[min(int(p*bins), bins-1)].append((p, y))
    reports, ece = [], 0.0
    for index, group in enumerate(groups):
        if not group:
            continue
        mean_p = sum(p for p, _ in group) / len(group)
        observed = sum(y for _, y in group) / len(group)
        error = abs(mean_p-observed)
        ece += len(group)/n * error
        reports.append({
            "bin": index, "count": len(group), "mean_probability": mean_p,
            "observed_rate": observed, "absolute_calibration_error": error,
            "observed_rate_wilson_95": _wilson(sum(y for _, y in group), len(group)),
        })
    return {
        "status": "DESCRIPTIVE_ONLY", "sample_count": n, "brier_score": brier,
        "expected_calibration_error": ece,
        "binning": {"method": "equal_width", "bin_count": bins},
        "bins": reports,
        "limitations": [
            "ECE depends on binning and sample composition.",
            "Brier score is a proper scoring rule, not a truth guarantee.",
            "Wilson intervals describe bin outcome proportions, not ECE uncertainty.",
            "Use held-out cases and independently adjudicated outcomes.",
        ],
    }


def fleiss_kappa(ratings: Sequence[Sequence[str]]) -> dict:
    """Compute Fleiss' kappa for a rectangular items-by-raters label matrix."""
    if not ratings:
        return {"status": "NOT_PROVIDED", "item_count": 0}
    if any(not isinstance(row, (list, tuple)) for row in ratings):
        raise TypeError("each rating row must be a list or tuple")
    raters = len(ratings[0])
    if raters < 2 or any(len(row) != raters for row in ratings):
        raise ValueError("ratings must be rectangular with at least two raters")
    if any(not isinstance(x, str) or not x.strip() for row in ratings for x in row):
        raise ValueError("ratings must contain nonempty string labels")
    categories = sorted({x for row in ratings for x in row})
    if len(categories) < 2:
        return {"status": "UNDEFINED", "item_count": len(ratings),
                "rater_count": raters, "reason": "fewer than two observed categories"}
    indexes = {x: i for i, x in enumerate(categories)}
    proportions = [0.0] * len(categories)
    agreements = []
    for row in ratings:
        counts = [0] * len(categories)
        for label in row:
            counts[indexes[label]] += 1
        for i, amount in enumerate(counts):
            proportions[i] += amount / (len(ratings) * raters)
        agreements.append((sum(x*x for x in counts)-raters)/(raters*(raters-1)))
    observed = sum(agreements)/len(agreements)
    expected = sum(x*x for x in proportions)
    if math.isclose(1-expected, 0):
        return {"status": "UNDEFINED", "item_count": len(ratings),
                "rater_count": raters, "reason": "chance agreement denominator is zero"}
    return {
        "status": "DESCRIPTIVE_ONLY", "item_count": len(ratings),
        "rater_count": raters, "categories": categories,
        "observed_agreement": observed, "expected_agreement": expected,
        "fleiss_kappa": (observed-expected)/(1-expected),
        "limitations": [
            "Agreement does not establish correctness or construct validity.",
            "A fixed number of raters per item is assumed.",
            "Kappa is sensitive to prevalence and marginal distributions.",
        ],
    }


def _walk(node: Mapping[str, Any]) -> Iterable[Mapping[str, Any]]:
    yield node
    for child in node.get("children", []):
        if not isinstance(child, Mapping):
            raise TypeError("TGA child entries must be objects")
        yield from _walk(child)


def _dimensions(report: Mapping[str, Any]) -> dict:
    totals = {"structural": 0, "connectivity": 0, "constraint": 0,
              "evidence": 0, "descriptive_invariant": 0}
    analyzed = 0
    for node in _walk(report["root"]):
        if node.get("analysis_status") != "ANALYZED":
            continue
        comparison = node.get("comparison")
        if not isinstance(comparison, Mapping):
            continue
        gaps = comparison.get("gaps", {})
        totals["structural"] += len(gaps.get("missing_nodes", [])) + len(gaps.get("extra_nodes", []))
        totals["connectivity"] += len(gaps.get("missing_edges", [])) + len(gaps.get("extra_edges", []))
        totals["constraint"] += len(gaps.get("constraint_mismatches", {}))
        totals["evidence"] += len(gaps.get("evidence_gaps", {}))
        totals["descriptive_invariant"] += len(gaps.get("invariant_deltas", {}))
        analyzed += 1
    result = {}
    for name in DIMENSIONS:
        if name in totals:
            count = totals[name]
            result[name] = {"status": "GAPS_IDENTIFIED" if count else "NO_DECLARED_GAPS",
                            "observed_gap_items": count}
        else:
            result[name] = {"status": "NOT_ASSESSED", "observed_gap_items": None}
    return {"status": "MEASURED_WITH_UNASSESSED_DIMENSIONS",
            "analyzed_gap_nodes": analyzed, "dimensions": result,
            "aggregation": "No universal composite score is calculated."}


def build_measurement(tga_report: Mapping[str, Any], *, measurement_id: str,
                      calibration_cases: Sequence[Mapping[str, Any]] = (),
                      evaluator_ratings: Sequence[Sequence[str]] = (),
                      calibration_bins: int = 10) -> dict:
    """Bind descriptive PEA measurements to a complete recursive TGA report."""
    if not isinstance(tga_report, Mapping):
        raise TypeError("tga_report must be a mapping")
    if tga_report.get("schema") != TGA_SCHEMA:
        raise ValueError(f"expected TGA schema {TGA_SCHEMA}")
    if tga_report.get("analysis_status") != "ANALYZED":
        raise ValueError("PEA requires a complete TGA analysis; incomplete reports fail closed")
    if not isinstance(measurement_id, str) or not measurement_id.strip():
        raise ValueError("measurement_id must be a nonempty string")
    if not isinstance(tga_report.get("root"), Mapping):
        raise ValueError("TGA report must contain a root object")
    unsigned = {
        "schema": SCHEMA, "measurement_id": measurement_id,
        "tga_report_digest": _digest(tga_report), "tga_report_schema": TGA_SCHEMA,
        "gap_measurements": _dimensions(tga_report),
        "calibration": calibration_metrics(calibration_cases, calibration_bins),
        "inter_rater_reliability": fleiss_kappa(evaluator_ratings),
        "measurement_scope": "caller-supplied TGA report and evaluator observations",
        "governance": {
            "advisory_only": True, "claim_promotion": "NOT_AUTHORIZED",
            "evidence_authenticity": "NOT_ASSESSED",
            "construct_validity": "NOT_ESTABLISHED",
            "scientific_truth": "NOT_ESTABLISHED",
            "independent_reproduction": "NOT_PERFORMED",
        },
        "limitations": [
            "Gap counts are descriptive counts of caller-supplied TGA report entries.",
            "Dynamic and causal gaps are not inferred by this adapter.",
            "Evidence status labels are not authenticated or independently resolved.",
            "Calibration requires independent adjudication and held-out outcomes.",
            "Inter-rater agreement does not establish correctness.",
            "No result authorizes a TECT-X claim-state transition.",
        ],
    }
    return {**unsigned, "measurement_digest": _digest(unsigned)}



def to_evidence_record(measurement: Mapping[str, Any], *, evidence_id: str,
                       source_id: str, locator: str, collected_at: str,
                       reviewer: str = "") -> EvidenceRecord:
    """Wrap a PEA result as a ResearchOS EvidenceRecord without assessing it."""
    if not isinstance(measurement, Mapping) or measurement.get("schema") != SCHEMA:
        raise ValueError("expected a PEA-Ω measurement record")
    digest = measurement.get("measurement_digest")
    unsigned = {key: value for key, value in measurement.items()
                if key != "measurement_digest"}
    if not isinstance(digest, str) or digest != _digest(unsigned):
        raise ValueError("PEA measurement digest is missing or invalid")
    if measurement.get("governance", {}).get("claim_promotion") != "NOT_AUTHORIZED":
        raise ValueError("PEA record violates the non-promotion contract")
    record = EvidenceRecord(
        evidence_id=evidence_id,
        source_id=source_id,
        locator=locator,
        evidence_type="measurement",
        collected_at=collected_at,
        method="PEA-Ω v1 measurement adapter",
        description="Advisory measurement of a complete TGA-Ω∞ report.",
        source_version=SCHEMA,
        reviewer=reviewer,
        metadata={
            "pea_measurement_digest": digest,
            "tga_report_digest": measurement.get("tga_report_digest"),
            "claim_promotion": "NOT_AUTHORIZED",
            "measurement_scope": measurement.get("measurement_scope"),
        },
    )
    errors = record.validate()
    if errors:
        raise ValueError("invalid ResearchOS evidence record: " + "; ".join(errors))
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description="Measure a complete TGA report with PEA-Ω")
    parser.add_argument("tga_report")
    parser.add_argument("--measurement-id", required=True)
    parser.add_argument("--calibration-cases")
    parser.add_argument("--ratings")
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--out", default="-")
    parser.add_argument("--evidence-out")
    parser.add_argument("--evidence-id")
    parser.add_argument("--source-id")
    parser.add_argument("--locator")
    parser.add_argument("--collected-at")
    parser.add_argument("--reviewer", default="")
    args = parser.parse_args(argv)
    report = json.loads(Path(args.tga_report).read_text(encoding="utf-8"))
    cases = json.loads(Path(args.calibration_cases).read_text(encoding="utf-8")) if args.calibration_cases else []
    ratings = json.loads(Path(args.ratings).read_text(encoding="utf-8")) if args.ratings else []
    result = build_measurement(report, measurement_id=args.measurement_id,
                               calibration_cases=cases, evaluator_ratings=ratings,
                               calibration_bins=args.bins)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.evidence_out:
        required = (args.evidence_id, args.source_id, args.locator, args.collected_at)
        if any(not isinstance(value, str) or not value.strip() for value in required):
            parser.error("--evidence-out requires --evidence-id, --source-id, --locator, and --collected-at")
        evidence = to_evidence_record(
            result, evidence_id=args.evidence_id, source_id=args.source_id,
            locator=args.locator, collected_at=args.collected_at, reviewer=args.reviewer,
        )
        Path(args.evidence_out).write_text(
            json.dumps(asdict(evidence), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    if args.out == "-":
        print(rendered, end="")
    else:
        Path(args.out).write_text(rendered, encoding="utf-8")
        print(f"PEA measurement written to {args.out}")


if __name__ == "__main__":
    main()
