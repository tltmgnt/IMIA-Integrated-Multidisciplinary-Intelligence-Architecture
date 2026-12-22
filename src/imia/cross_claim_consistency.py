"""Cross-claim consistency, contradiction detection, and reconciliation.

This engine detects conflicts only from explicitly structured proposition keys,
polarities, values, scopes, and assumptions. It does not infer semantic
contradictions from arbitrary natural-language claim text or adjudicate truth.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone


class ConsistencyError(ValueError):
    """Invalid claim corpus or reconciliation operation."""


POLARITIES = {"AFFIRMS", "NEGATES"}


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          allow_nan=False)
    except (TypeError, ValueError):
        raise ConsistencyError("inputs must be finite JSON-compatible values")


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


class CrossClaimConsistencyEngine:
    GENESIS = "0" * 64

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS consistency_reports(
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id TEXT UNIQUE NOT NULL,
            report_json TEXT NOT NULL,
            previous_hash TEXT NOT NULL,
            record_hash TEXT NOT NULL,
            created_at TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS consistency_reports_no_update
        BEFORE UPDATE ON consistency_reports BEGIN
            SELECT RAISE(ABORT,'consistency report ledger is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS consistency_reports_no_delete
        BEFORE DELETE ON consistency_reports BEGIN
            SELECT RAISE(ABORT,'consistency report ledger is append-only');
        END;
        """)
        self.db.commit()

    def close(self):
        self.db.close()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise ConsistencyError(field + " must be non-empty text")
        return value.strip()

    @classmethod
    def _normalize_claim(cls, claim):
        if not isinstance(claim, dict):
            raise ConsistencyError("each claim must be an object")
        required = ("claim_id", "campaign_id", "proposition_key", "polarity")
        item = dict(claim)
        for field in required:
            item[field] = cls._text(item.get(field), field)
        if item["polarity"] not in POLARITIES:
            raise ConsistencyError("polarity must be AFFIRMS or NEGATES")
        item.setdefault("value", None)
        item.setdefault("scope", "unspecified")
        item.setdefault("assumptions", [])
        item.setdefault("evidence_refs", [])
        item.setdefault("exclusive_values", [])
        item.setdefault("statement", "")
        if not isinstance(item["scope"], str) or not item["scope"].strip():
            raise ConsistencyError("scope must be non-empty text")
        if not isinstance(item["assumptions"], list):
            raise ConsistencyError("assumptions must be a list")
        if not isinstance(item["evidence_refs"], list):
            raise ConsistencyError("evidence_refs must be a list")
        if not isinstance(item["exclusive_values"], list):
            raise ConsistencyError("exclusive_values must be a list")
        if not isinstance(item["statement"], str):
            raise ConsistencyError("statement must be text")
        for assumption in item["assumptions"]:
            if not isinstance(assumption, dict) or not isinstance(assumption.get("key"), str) or not assumption["key"].strip() or "value" not in assumption:
                raise ConsistencyError("each assumption requires a non-empty key and value")
        _canonical(item)
        return item

    @staticmethod
    def _same_scope(left, right):
        # Unspecified scope is treated as potentially overlapping, not identical proof.
        return left["scope"] == right["scope"] or "unspecified" in (left["scope"], right["scope"])

    @staticmethod
    def _assumption_conflicts(left, right):
        a = {x["key"]: x["value"] for x in left["assumptions"]}
        b = {x["key"]: x["value"] for x in right["assumptions"]}
        return [{"key": key, "left_value": a[key], "right_value": b[key]}
                for key in sorted(set(a) & set(b)) if a[key] != b[key]]

    @staticmethod
    def _value_conflict(left, right):
        if left["value"] == right["value"]:
            return False
        # A conflict between distinct values is asserted only when at least one
        # claim explicitly declares the other value mutually exclusive.
        return (right["value"] in left["exclusive_values"] or
                left["value"] in right["exclusive_values"])

    def analyze(self, claims, *, corpus_id="default"):
        corpus_id = self._text(corpus_id, "corpus_id")
        if not isinstance(claims, list) or len(claims) < 1:
            raise ConsistencyError("claims must be a non-empty list")
        normalized = [self._normalize_claim(x) for x in claims]
        ids = [x["claim_id"] for x in normalized]
        if len(ids) != len(set(ids)):
            raise ConsistencyError("claim_id values must be unique within a corpus")

        findings, pairs_seen = [], set()
        ordered = sorted(normalized, key=lambda x: x["claim_id"])
        for index, left in enumerate(ordered):
            for right in ordered[index + 1:]:
                if not self._same_scope(left, right):
                    continue
                pair = (left["claim_id"], right["claim_id"])
                if left["proposition_key"] == right["proposition_key"]:
                    assumption_conflicts = self._assumption_conflicts(left, right)
                    if (left["polarity"] != right["polarity"] or
                        self._value_conflict(left, right)):
                        kind = "DIRECT_CONTRADICTION"
                        explanation = ("Opposing structured polarity or explicitly exclusive values "
                                       "were registered for the same proposition key.")
                    elif left["value"] == right["value"]:
                        kind = "DUPLICATE_OR_CORROBORATING_CLAIM"
                        explanation = "Claims share proposition key, polarity, and value; independence is not established."
                    else:
                        kind = "POTENTIAL_VALUE_CONFLICT"
                        explanation = "Claims differ in value, but neither explicitly declares the values mutually exclusive."
                    if assumption_conflicts:
                        kind = "DIRECT_CONTRADICTION" if kind == "DIRECT_CONTRADICTION" else "ASSUMPTION_CONFLICT"
                        explanation += " Their declared assumptions also disagree."
                    finding = {
                        "finding_id": str(uuid.uuid4()), "kind": kind,
                        "claim_ids": list(pair), "campaign_ids": sorted({left["campaign_id"],right["campaign_id"]}),
                        "proposition_key": left["proposition_key"],
                        "scope": [left["scope"],right["scope"]],
                        "assumption_conflicts": assumption_conflicts,
                        "evidence_refs": {
                            left["claim_id"]: left["evidence_refs"],
                            right["claim_id"]: right["evidence_refs"]},
                        "explanation": explanation,
                        "truth_adjudicated": False,
                    }
                    findings.append(finding)
                    pairs_seen.add(pair)
                else:
                    assumption_conflicts = self._assumption_conflicts(left, right)
                    if assumption_conflicts:
                        findings.append({
                            "finding_id":str(uuid.uuid4()),"kind":"ASSUMPTION_CONFLICT",
                            "claim_ids":list(pair),
                            "campaign_ids":sorted({left["campaign_id"],right["campaign_id"]}),
                            "proposition_key":None,"scope":[left["scope"],right["scope"]],
                            "assumption_conflicts":assumption_conflicts,
                            "evidence_refs":{left["claim_id"]:left["evidence_refs"],
                                             right["claim_id"]:right["evidence_refs"]},
                            "explanation":"Claims rely on incompatible declared assumptions.",
                            "truth_adjudicated":False})
                        pairs_seen.add(pair)

        # Every conflict-like finding receives a test-design prompt. This is a
        # proposal for human protocol design, not an executable experiment.
        for finding in findings:
            if finding["kind"] in {"DIRECT_CONTRADICTION","ASSUMPTION_CONFLICT",
                                   "POTENTIAL_VALUE_CONFLICT"}:
                finding["reconciliation"] = {
                    "status":"EXPERIMENT_DESIGN_REQUIRED",
                    "competing_claims":finding["claim_ids"],
                    "discriminating_question":
                        "Which measurable observation would differ between the registered claim alternatives?",
                    "required_design_fields":[
                        "operationalized_variable","measurement_method","controls",
                        "sample_or_domain","expected_observation_by_claim",
                        "uncertainty_model","preregistered_analysis"],
                    "experiment_executed":False,
                    "claim_state_changed":False}
        report = {
            "schema":"imia.cross-claim-consistency-report/1.0",
            "report_id":str(uuid.uuid4()),"corpus_id":corpus_id,
            "created_at":datetime.now(timezone.utc).isoformat(),
            "claim_count":len(normalized),
            "campaign_count":len({x["campaign_id"] for x in normalized}),
            "finding_count":len(findings),
            "findings":findings,
            "summary":{
                "direct_contradictions":sum(x["kind"]=="DIRECT_CONTRADICTION" for x in findings),
                "assumption_conflicts":sum(x["kind"]=="ASSUMPTION_CONFLICT" for x in findings),
                "potential_value_conflicts":sum(x["kind"]=="POTENTIAL_VALUE_CONFLICT" for x in findings),
                "duplicate_or_corroborating":sum(x["kind"]=="DUPLICATE_OR_CORROBORATING_CLAIM" for x in findings)},
            "epistemic_limits":[
                "Detection is based on explicit structured proposition keys, polarity, scope, and assumptions.",
                "Natural-language semantic contradictions are not inferred by this deterministic engine.",
                "Different evidence references do not establish independent replication.",
                "A conflict finding does not determine which claim is correct or false.",
                "Suggested discriminating questions are not complete protocols and no experiment is executed.",
                "No claim state is changed; governed transition remains a separate operation."
            ]}
        self._persist(report)
        return report

    def _persist(self, report):
        row = self.db.execute("SELECT record_hash FROM consistency_reports ORDER BY seq DESC LIMIT 1").fetchone()
        previous = row[0] if row else self.GENESIS
        record = {"report":report,"previous_hash":previous}
        record_hash = _digest(record)
        with self.db:
            self.db.execute("INSERT INTO consistency_reports(report_id,report_json,previous_hash,record_hash,created_at) VALUES(?,?,?,?,?)",
                            (report["report_id"],_canonical(report),previous,record_hash,report["created_at"]))
        return record_hash

    def get_report(self, report_id):
        row = self.db.execute("SELECT report_json,previous_hash,record_hash FROM consistency_reports WHERE report_id=?",
                              (report_id,)).fetchone()
        if row is None:
            return None
        return {"report":json.loads(row[0]),"previous_hash":row[1],"record_hash":row[2]}

    def verify_ledger(self):
        previous, checked = self.GENESIS, 0
        for report_json, prev, stored in self.db.execute(
            "SELECT report_json,previous_hash,record_hash FROM consistency_reports ORDER BY seq"):
            record = {"report":json.loads(report_json),"previous_hash":prev}
            if prev != previous or _digest(record) != stored:
                return {"valid":False,"records_checked":checked,"failed_sequence":checked+1}
            previous, checked = stored, checked+1
        return {"valid":True,"records_checked":checked,"head_hash":previous}
