"""M50: classify M47 experiment outcomes, not logical necessity.

Input must be trusted M47 output. Hashes check consistency, not authenticity.
"""
from hashlib import sha256
import json


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def classify(experiments, reconciliation):
    """Summarize M47 outcomes with explicit limits; never promote a claim.

    This does not verify that a variant removes only the named lemma or
    preserves the statement. Those checks require independent review.
    """
    for value, field, schema in (
        (experiments, "evidence_sha256", "imia.proof-dependency-experiments/1.0"),
        (reconciliation, "evidence_sha256", "imia.proof-graph-reconciliation/1.0"),
    ):
        if not isinstance(value, dict) or value.get("schema") != schema:
            raise ValueError("unsupported evidence schema")
        payload = dict(value)
        expected = payload.pop(field, None)
        if not isinstance(expected, str) or expected != _hash(payload):
            raise ValueError("evidence digest mismatch")
        if payload.get("claim_promoted") is not False:
            raise ValueError("claim promotion not permitted")
    if experiments.get("logical_necessity_proven") is not False:
        raise ValueError("necessity claim not permitted")
    if reconciliation.get("logical_necessity_proven") is not False:
        raise ValueError("necessity claim not permitted")
    graph = experiments.get("graph", {})
    if not isinstance(graph, dict):
        raise ValueError("invalid graph")
    if not isinstance(graph.get("root"), str) or not graph["root"]:
        raise ValueError("invalid root")
    order = graph.get("order")
    if (not isinstance(order, list) or not order
            or any(not isinstance(n, str) or not n for n in order)
            or len(set(order)) != len(order) or graph["root"] not in order):
        raise ValueError("invalid graph order")
    if graph.get("root") != reconciliation.get("root"):
        raise ValueError("root mismatch")
    # M47 hashes the declared graph; M49 records the same canonical digest.
    digest = graph.get("graph_sha256")
    if (not isinstance(digest, str) or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)
            or digest != reconciliation.get("declared_graph_sha256")):
        raise ValueError("declared graph mismatch")
    base = experiments.get("baseline", {})
    if not isinstance(base, dict):
        raise ValueError("invalid baseline")
    rows = experiments.get("experiments")
    if not isinstance(rows, list):
        raise ValueError("invalid experiments")
    seen, outcomes = set(), []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid experiment")
        lemma = row.get("lemma")
        if not isinstance(lemma, str) or not lemma or lemma in seen:
            raise ValueError("invalid or duplicate lemma")
        if lemma not in set(graph.get("order", [])) - {graph.get("root")}:
            raise ValueError("lemma outside reachable graph")
        seen.add(lemma)
        status = row.get("status")
        result = row.get("result", {})
        if not isinstance(result, dict):
            raise ValueError("invalid variant result")
        if base.get("gate") != "REVIEW_REQUIRED":
            label = "BASELINE_NOT_ACCEPTED"
        elif status == "VARIANT_ACCEPTED_REVIEW_REQUIRED" and result.get("gate") == "REVIEW_REQUIRED":
            label = "VARIANT_ACCEPTED_REVIEW_REQUIRED"
        elif status == "VARIANT_BLOCKED" and result.get("gate") == "BLOCKED":
            label = "VARIANT_BLOCKED_CAUSE_UNRESOLVED"
        else:
            label = "INCONCLUSIVE"
        outcomes.append({"lemma": lemma, "classification": label})
    report = {"schema": "imia.counterfactual-assurance/1.0",
              "root": graph.get("root"),
              "experiment_evidence_sha256": experiments["evidence_sha256"],
              "reconciliation_evidence_sha256": reconciliation["evidence_sha256"],
              "reconciliation_status": reconciliation.get("status"),
              "outcomes": sorted(outcomes, key=lambda x: x["lemma"]),
              "untested_lemmas": sorted(set(graph.get("order", [])) - seen - {graph.get("root")}),
              "semantic_removal_verified": False,
              "logical_necessity_proven": False,
              "claim_promoted": False, "human_review_required": True,
              "limitations": ["No statement equivalence or isolated removal verified",
                              "Blocked variants may reflect execution or proof failures",
                              "Hashes do not authenticate evidence"]}
    report["evidence_sha256"] = _hash(report)
    return report
