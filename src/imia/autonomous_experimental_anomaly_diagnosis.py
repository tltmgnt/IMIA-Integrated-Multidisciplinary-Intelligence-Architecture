"""Evidence-bounded anomaly triage for experimental replication discrepancies.

Diagnostic flags are supplied observations, not authenticated facts or causal proof.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from enum import Enum
import hashlib, json
from typing import Any


class Cause(str, Enum):
    MEASUREMENT_UNCERTAINTY = "MEASUREMENT_UNCERTAINTY"
    CALIBRATION_CONCERN = "CALIBRATION_CONCERN"
    PROTOCOL_DEVIATION = "PROTOCOL_DEVIATION"
    PROVENANCE_GAP = "PROVENANCE_GAP"
    ENVIRONMENTAL_DIFFERENCE = "ENVIRONMENTAL_DIFFERENCE"
    SAMPLE_OR_POPULATION_DIFFERENCE = "SAMPLE_OR_POPULATION_DIFFERENCE"
    ANALYSIS_PIPELINE_DIFFERENCE = "ANALYSIS_PIPELINE_DIFFERENCE"
    UNEXPLAINED = "UNEXPLAINED"


@dataclass(frozen=True)
class ReplicationEvidence:
    record_id: str
    outcome: str
    protocol_digest: str
    laboratory_id: str
    instrument_id: str
    calibration_ref: str
    provenance_ref: str
    uncertainty_summary: str
    protocol_deviations: tuple[str, ...] = ()
    environmental_differences: tuple[str, ...] = ()
    sample_differences: tuple[str, ...] = ()
    analysis_differences: tuple[str, ...] = ()

    def __post_init__(self):
        required=(self.record_id,self.outcome,self.protocol_digest,self.laboratory_id,
                  self.instrument_id,self.calibration_ref,self.provenance_ref,self.uncertainty_summary)
        if any(not x.strip() for x in required):
            raise ValueError("all evidence identity and provenance fields are required")


@dataclass(frozen=True)
class CauseHypothesis:
    cause: Cause
    rationale: str
    supporting_indicators: tuple[str, ...]
    status: str = "UNVERIFIED_HYPOTHESIS"


@dataclass(frozen=True)
class DiagnosticReport:
    report_id: str
    source_record_id: str
    replication_record_id: str
    observed_discrepancy: str
    hypotheses: tuple[CauseHypothesis, ...]
    unresolved_questions: tuple[str, ...]
    recommended_checks: tuple[str, ...]
    disposition: str = "HUMAN_REVIEW_REQUIRED"
    limitations: tuple[str, ...] = (
        "Inputs are caller-supplied and not independently authenticated.",
        "Indicators support triage hypotheses, not causal attribution.",
        "No theory rejection, claim-status change, or evidence promotion occurs automatically.",
    )


class ExperimentalAnomalyRegistry:
    def __init__(self):
        self._reports: dict[str, DiagnosticReport] = {}
        self._events: list[dict[str, Any]] = []

    @staticmethod
    def _hash(value: Any) -> str:
        raw=json.dumps(value,sort_keys=True,separators=(",",":"),default=str)
        return hashlib.sha256(raw.encode()).hexdigest()

    def diagnose(self, report_id: str, source: ReplicationEvidence,
                 replication: ReplicationEvidence) -> DiagnosticReport:
        if report_id in self._reports:
            raise ValueError("diagnostic report is immutable once registered")
        if source.record_id == replication.record_id:
            raise ValueError("source and replication must be distinct records")
        if source.outcome == replication.outcome:
            discrepancy="No outcome discrepancy declared; diagnosis may still review metadata differences."
        else:
            discrepancy=f"Outcome differs: source={source.outcome}; replication={replication.outcome}."
        candidates: list[CauseHypothesis]=[]
        def add(cause, rationale, indicators):
            candidates.append(CauseHypothesis(cause,rationale,tuple(indicators)))
        if source.uncertainty_summary != replication.uncertainty_summary:
            add(Cause.MEASUREMENT_UNCERTAINTY,
                "The supplied uncertainty summaries differ.",
                ("source and replication uncertainty summaries are not identical",))
        if source.calibration_ref != replication.calibration_ref:
            add(Cause.CALIBRATION_CONCERN,
                "Different calibration references require traceability and validity review.",
                ("calibration references differ",))
        if source.protocol_digest != replication.protocol_digest:
            add(Cause.PROTOCOL_DEVIATION,
                "Protocol digests differ; determine whether the difference was authorized and material.",
                ("protocol digests differ",))
        if replication.protocol_deviations:
            add(Cause.PROTOCOL_DEVIATION,
                "Replication record declares one or more protocol deviations.",
                replication.protocol_deviations)
        if source.provenance_ref != replication.provenance_ref:
            add(Cause.PROVENANCE_GAP,
                "Distinct provenance references require chain-of-custody and completeness review.",
                ("provenance references differ",))
        if source.environmental_differences or replication.environmental_differences:
            add(Cause.ENVIRONMENTAL_DIFFERENCE,
                "Environmental differences were declared in at least one record.",
                source.environmental_differences+replication.environmental_differences)
        if source.sample_differences or replication.sample_differences:
            add(Cause.SAMPLE_OR_POPULATION_DIFFERENCE,
                "Sample or population differences were declared.",
                source.sample_differences+replication.sample_differences)
        if source.analysis_differences or replication.analysis_differences:
            add(Cause.ANALYSIS_PIPELINE_DIFFERENCE,
                "Analysis pipeline differences were declared.",
                source.analysis_differences+replication.analysis_differences)
        if not candidates:
            add(Cause.UNEXPLAINED,
                "No cause indicator was supplied; discrepancy remains unexplained.",
                ("no diagnostic indicators provided",))
        questions=(
            "Are raw measurements available and independently reviewable?",
            "Were calibration records valid at the measurement dates?",
            "Were protocol deviations preregistered, justified, and impact-assessed?",
            "Are environmental and sample differences quantified?",
            "Can an independent analyst reproduce the analysis from raw data?",
        )
        checks=tuple(dict.fromkeys(
            ["Preserve source and replication raw data with immutable identifiers.",
             "Have an independent reviewer inspect calibration and instrument traceability.",
             "Reconstruct protocol execution and document every deviation.",
             "Re-run the declared analysis from raw data using a blinded independent analyst.",
             "Assess environmental and sample differences before pooling results."]
        ))
        report=DiagnosticReport(report_id,source.record_id,replication.record_id,
                                discrepancy,tuple(candidates),questions,checks)
        self._reports[report_id]=report
        self._append("ANOMALY_DIAGNOSIS_RECORDED",{"report":asdict(report),
                                                   "source_digest":self._hash(source),
                                                   "replication_digest":self._hash(replication)})
        return report

    def get_report(self, report_id: str) -> DiagnosticReport:
        return self._reports[report_id]

    def audit_events(self) -> tuple[dict[str,Any],...]:
        return tuple(dict(x) for x in self._events)

    def _append(self,event_type,payload):
        previous=self._events[-1]["event_hash"] if self._events else "GENESIS"
        body={"sequence":len(self._events)+1,"previous_hash":previous,
              "event_type":event_type,"payload":payload}
        body["event_hash"]=self._hash(body)
        self._events.append(body)

    def verify_audit_chain(self) -> bool:
        previous="GENESIS"
        for i,event in enumerate(self._events,1):
            body={k:v for k,v in event.items() if k!="event_hash"}
            if body["sequence"]!=i or body["previous_hash"]!=previous or self._hash(body)!=event["event_hash"]:
                return False
            previous=event["event_hash"]
        return True
