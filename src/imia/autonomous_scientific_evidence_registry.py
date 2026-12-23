"""Governed integration of scientific claims and linked evidence artifacts.

This registry stores references and declared digests. It does not authenticate
external artifacts or independently establish scientific truth.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from enum import Enum
import hashlib, json
from typing import Any


class EvidenceKind(str, Enum):
    THEORY_REVISION = "THEORY_REVISION"
    PREDICTION_PROTOCOL = "PREDICTION_PROTOCOL"
    OBSERVATION = "OBSERVATION"
    REPLICATION = "REPLICATION"
    ANOMALY_DIAGNOSIS = "ANOMALY_DIAGNOSIS"
    REPRODUCTION_REPORT = "REPRODUCTION_REPORT"
    FORMAL_PROOF = "FORMAL_PROOF"
    EXTERNAL_SOURCE = "EXTERNAL_SOURCE"


class ClaimStatus(str, Enum):
    PROPOSED = "PROPOSED"
    UNDER_REVIEW = "UNDER_REVIEW"
    SUPPORTED = "SUPPORTED"
    REJECTED = "REJECTED"
    INCONCLUSIVE = "INCONCLUSIVE"
    FURTHER_TESTING = "FURTHER_TESTING"


class ReviewDecision(str, Enum):
    SUPPORT = "SUPPORT"
    REJECT = "REJECT"
    INCONCLUSIVE = "INCONCLUSIVE"
    FURTHER_TESTING = "FURTHER_TESTING"


@dataclass(frozen=True)
class EvidenceArtifact:
    artifact_id: str
    kind: EvidenceKind
    source_milestone: str
    source_record_id: str
    content_digest: str
    provenance_ref: str
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        if not all((self.artifact_id,self.source_milestone,self.source_record_id,
                    self.content_digest,self.provenance_ref)):
            raise ValueError("evidence identifiers, digest, and provenance are required")


@dataclass(frozen=True)
class ScientificClaim:
    claim_id: str
    statement: str
    version: int = 1
    status: ClaimStatus = ClaimStatus.PROPOSED

    def __post_init__(self):
        if not self.claim_id.strip() or not self.statement.strip() or self.version < 1:
            raise ValueError("claim id, statement, and positive version are required")


@dataclass(frozen=True)
class Review:
    reviewer_id: str
    decision: ReviewDecision
    rationale: str
    evidence_snapshot_digest: str

    def __post_init__(self):
        if not all((self.reviewer_id.strip(),self.rationale.strip(),self.evidence_snapshot_digest.strip())):
            raise ValueError("reviewer, rationale, and evidence snapshot digest are required")


@dataclass(frozen=True)
class ReconciliationResult:
    claim_id: str
    prior_status: ClaimStatus
    resulting_status: ClaimStatus
    decision: ReviewDecision
    evidence_snapshot_digest: str
    reviewer_ids: tuple[str, ...]
    rationale: str


class ScientificEvidenceRegistry:
    """In-memory reference registry with explicit two-reviewer authorization."""

    def __init__(self, authorized_reviewers: set[str]):
        self._authorized=set(authorized_reviewers)
        self._claims: dict[str,ScientificClaim]={}
        self._artifacts: dict[str,EvidenceArtifact]={}
        self._links: dict[str,list[str]]={}
        self._reviews: dict[str,list[Review]]={}
        self._results: dict[str,ReconciliationResult]={}
        self._events: list[dict[str,Any]]=[]

    @staticmethod
    def _hash(value: Any) -> str:
        raw=json.dumps(value,sort_keys=True,separators=(",",":"),default=str)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _append(self,event_type,payload):
        previous=self._events[-1]["event_hash"] if self._events else "GENESIS"
        body={"sequence":len(self._events)+1,"previous_hash":previous,
              "event_type":event_type,"payload":payload}
        body["event_hash"]=self._hash(body)
        self._events.append(body)

    def register_claim(self,claim:ScientificClaim) -> str:
        if claim.claim_id in self._claims:
            raise ValueError("claim already registered")
        self._claims[claim.claim_id]=claim
        self._links[claim.claim_id]=[]
        digest=self._hash(claim)
        self._append("CLAIM_REGISTERED",{"claim":asdict(claim),"digest":digest})
        return digest

    def register_evidence(self,artifact:EvidenceArtifact) -> str:
        if artifact.artifact_id in self._artifacts:
            raise ValueError("evidence artifact already registered")
        self._artifacts[artifact.artifact_id]=artifact
        digest=self._hash(artifact)
        self._append("EVIDENCE_ARTIFACT_REGISTERED",{"artifact":asdict(artifact),"digest":digest})
        return digest

    def link_evidence(self,claim_id:str,artifact_id:str) -> str:
        if claim_id not in self._claims:
            raise KeyError("claim is not registered")
        if artifact_id not in self._artifacts:
            raise KeyError("evidence artifact is not registered")
        if artifact_id in self._links[claim_id]:
            raise ValueError("evidence is already linked to this claim")
        self._links[claim_id].append(artifact_id)
        snapshot=self.evidence_snapshot_digest(claim_id)
        self._append("EVIDENCE_LINKED_TO_CLAIM",{"claim_id":claim_id,
                                                  "artifact_id":artifact_id,
                                                  "snapshot_digest":snapshot})
        return snapshot

    def evidence_snapshot_digest(self,claim_id:str) -> str:
        if claim_id not in self._claims:
            raise KeyError("claim is not registered")
        records=[asdict(self._artifacts[x]) for x in sorted(self._links[claim_id])]
        return self._hash({"claim":asdict(self._claims[claim_id]),"evidence":records})

    def submit_for_review(self,claim_id:str) -> str:
        claim=self._claims[claim_id]
        if claim.status not in (ClaimStatus.PROPOSED,ClaimStatus.FURTHER_TESTING,
                                ClaimStatus.INCONCLUSIVE,ClaimStatus.SUPPORTED):
            raise ValueError("claim status cannot be submitted for review")
        if not self._links[claim_id]:
            raise ValueError("at least one evidence artifact must be linked")
        updated=ScientificClaim(claim.claim_id,claim.statement,claim.version+1,ClaimStatus.UNDER_REVIEW)
        self._claims[claim_id]=updated
        self._reviews[claim_id]=[]
        digest=self.evidence_snapshot_digest(claim_id)
        self._append("CLAIM_SUBMITTED_FOR_REVIEW",{"claim_id":claim_id,"snapshot_digest":digest})
        return digest

    def add_review(self,claim_id:str,review:Review) -> None:
        claim=self._claims[claim_id]
        if claim.status!=ClaimStatus.UNDER_REVIEW:
            raise ValueError("claim is not under review")
        if review.reviewer_id not in self._authorized:
            raise PermissionError("reviewer is not authorized")
        current=self.evidence_snapshot_digest(claim_id)
        if review.evidence_snapshot_digest!=current:
            raise ValueError("review is bound to a stale evidence snapshot")
        reviews=self._reviews[claim_id]
        if any(x.reviewer_id==review.reviewer_id for x in reviews):
            raise ValueError("reviewer may review a claim only once per review cycle")
        reviews.append(review)
        self._append("CLAIM_REVIEW_RECORDED",{"claim_id":claim_id,"review":asdict(review)})

    def reconcile(self,claim_id:str) -> ReconciliationResult:
        claim=self._claims[claim_id]
        if claim.status!=ClaimStatus.UNDER_REVIEW:
            raise ValueError("claim is not under review")
        reviews=self._reviews[claim_id]
        if len(reviews)<2 or len({r.reviewer_id for r in reviews})<2:
            raise ValueError("two distinct authorized reviewers are required")
        decisions={r.decision for r in reviews}
        if len(decisions)!=1:
            raise ValueError("reviewers disagree; claim remains under review for escalation")
        decision=next(iter(decisions))
        status={
            ReviewDecision.SUPPORT:ClaimStatus.SUPPORTED,
            ReviewDecision.REJECT:ClaimStatus.REJECTED,
            ReviewDecision.INCONCLUSIVE:ClaimStatus.INCONCLUSIVE,
            ReviewDecision.FURTHER_TESTING:ClaimStatus.FURTHER_TESTING,
        }[decision]
        snapshot=self.evidence_snapshot_digest(claim_id)
        if any(r.evidence_snapshot_digest!=snapshot for r in reviews):
            raise ValueError("evidence changed during review; a new review cycle is required")
        result=ReconciliationResult(claim_id,claim.status,status,decision,snapshot,
                                    tuple(r.reviewer_id for r in reviews),
                                    "Two distinct authorized reviewers reached the same decision.")
        self._claims[claim_id]=ScientificClaim(claim.claim_id,claim.statement,claim.version+1,status)
        self._results[claim_id]=result
        self._append("CLAIM_RECONCILED",{"result":asdict(result),
                                          "new_claim_digest":self._hash(self._claims[claim_id])})
        return result

    def get_claim(self,claim_id:str) -> ScientificClaim:
        return self._claims[claim_id]

    def linked_evidence(self,claim_id:str) -> tuple[EvidenceArtifact,...]:
        return tuple(self._artifacts[x] for x in self._links[claim_id])

    def audit_events(self) -> tuple[dict[str,Any],...]:
        return tuple(dict(x) for x in self._events)

    def verify_audit_chain(self) -> bool:
        previous="GENESIS"
        for i,event in enumerate(self._events,1):
            body={k:v for k,v in event.items() if k!="event_hash"}
            if body["sequence"]!=i or body["previous_hash"]!=previous or self._hash(body)!=event["event_hash"]:
                return False
            previous=event["event_hash"]
        return True
