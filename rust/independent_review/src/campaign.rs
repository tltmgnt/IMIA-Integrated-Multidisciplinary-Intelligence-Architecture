//! Workstream-isolated campaign contracts for the IMIA Ω∞ engineering supervisor.
//!
//! These contracts bind evidence to one workstream and one exact source commit.
//! They do not authenticate writers, execute workers, or make TECT-X decisions.
use std::collections::BTreeSet;

pub const CAMPAIGN_SCHEMA: &str = "imia.engineering.campaign.v1";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum WorkstreamKind {
    ActivePullRequest,
    HistoricalBaseline,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PullRequestState {
    Open,
    Draft,
    Merged,
    ClosedUnmerged,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum GateState {
    Pass,
    Fail,
    Pending,
    NotEstablished,
    NotApplicable,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TectDecision {
    Accept,
    Reject,
    Revalidate,
    Escalate,
    Pending,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Workstream {
    pub id: String,
    pub pull_request: u64,
    pub kind: WorkstreamKind,
    pub pr_state: PullRequestState,
    pub head_sha: String,
    /// Actual GitHub merge commit for an immutable historical baseline.
    pub merge_commit_sha: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EvidenceRecord {
    pub id: String,
    pub workstream_id: String,
    pub source_sha: String,
    pub evidence_type: String,
    pub gate_state: GateState,
    pub artifact_sha256: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Gate {
    pub id: String,
    pub workstream_id: String,
    pub required: bool,
    pub evidence_ids: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WorkstreamDecision {
    pub workstream_id: String,
    pub decision: TectDecision,
    pub rationale: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Campaign {
    pub schema: String,
    pub id: String,
    pub workstreams: Vec<Workstream>,
    pub evidence: Vec<EvidenceRecord>,
    pub gates: Vec<Gate>,
    pub decisions: Vec<WorkstreamDecision>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CampaignError {
    EmptyField(&'static str),
    InvalidSchema,
    InvalidPullRequestNumber,
    InvalidCommitSha,
    InvalidArtifactDigest,
    DuplicateWorkstream,
    DuplicateEvidence,
    DuplicateGate,
    DuplicateDecision,
    MissingWorkstream,
    MissingEvidence,
    CrossWorkstreamEvidence,
    StaleEvidence,
    HistoricalTargetMustBeMerged,
    MissingHistoricalMergeCommit,
    ActiveTargetCannotBeMerged,
    ActiveWorkstreamHasMergeCommit,
    MissingRequiredEvidence,
    RequiredGateNotPassed,
    DuplicateEvidenceReference,
    DecisionRationaleRequired,
    InvalidAcceptDecision,
}

impl Campaign {
    pub fn validate(&self) -> Result<(), CampaignError> {
        if self.schema != CAMPAIGN_SCHEMA {
            return Err(CampaignError::InvalidSchema);
        }
        required(&self.id, "campaign id")?;
        if self.workstreams.is_empty() {
            return Err(CampaignError::EmptyField("workstreams"));
        }

        let mut workstream_ids = BTreeSet::new();
        let mut pr_numbers = BTreeSet::new();
        for stream in &self.workstreams {
            required(&stream.id, "workstream id")?;
            if stream.pull_request == 0 {
                return Err(CampaignError::InvalidPullRequestNumber);
            }
            validate_commit(&stream.head_sha)?;
            if !workstream_ids.insert(stream.id.as_str()) {
                return Err(CampaignError::DuplicateWorkstream);
            }
            if !pr_numbers.insert(stream.pull_request) {
                return Err(CampaignError::DuplicateWorkstream);
            }
            if let Some(merge_sha) = &stream.merge_commit_sha {
                validate_commit(merge_sha)?;
            }
            match (
                stream.kind,
                stream.pr_state,
                stream.merge_commit_sha.is_some(),
            ) {
                (WorkstreamKind::HistoricalBaseline, PullRequestState::Merged, true) => {}
                (WorkstreamKind::HistoricalBaseline, PullRequestState::Merged, false) => {
                    return Err(CampaignError::MissingHistoricalMergeCommit)
                }
                (WorkstreamKind::HistoricalBaseline, _, _) => {
                    return Err(CampaignError::HistoricalTargetMustBeMerged)
                }
                (WorkstreamKind::ActivePullRequest, PullRequestState::Merged, _) => {
                    return Err(CampaignError::ActiveTargetCannotBeMerged)
                }
                (WorkstreamKind::ActivePullRequest, _, true) => {
                    return Err(CampaignError::ActiveWorkstreamHasMergeCommit)
                }
                (WorkstreamKind::ActivePullRequest, _, false) => {}
            }
        }

        let mut evidence_ids = BTreeSet::new();
        for evidence in &self.evidence {
            required(&evidence.id, "evidence id")?;
            required(&evidence.workstream_id, "evidence workstream id")?;
            required(&evidence.evidence_type, "evidence type")?;
            validate_commit(&evidence.source_sha)?;
            if !evidence_ids.insert(evidence.id.as_str()) {
                return Err(CampaignError::DuplicateEvidence);
            }
            let stream = self
                .workstream(&evidence.workstream_id)
                .ok_or(CampaignError::MissingWorkstream)?;
            if evidence.source_sha != stream.head_sha {
                return Err(CampaignError::StaleEvidence);
            }
            if let Some(digest) = &evidence.artifact_sha256 {
                validate_digest(digest)?;
            }
        }

        let mut gate_ids = BTreeSet::new();
        for gate in &self.gates {
            required(&gate.id, "gate id")?;
            if !gate_ids.insert(gate.id.as_str()) {
                return Err(CampaignError::DuplicateGate);
            }
            if self.workstream(&gate.workstream_id).is_none() {
                return Err(CampaignError::MissingWorkstream);
            }
            let mut refs = BTreeSet::new();
            for evidence_id in &gate.evidence_ids {
                if !refs.insert(evidence_id.as_str()) {
                    return Err(CampaignError::DuplicateEvidenceReference);
                }
                let evidence = self
                    .evidence
                    .iter()
                    .find(|item| item.id == *evidence_id)
                    .ok_or(CampaignError::MissingEvidence)?;
                if evidence.workstream_id != gate.workstream_id {
                    return Err(CampaignError::CrossWorkstreamEvidence);
                }
                let stream = self
                    .workstream(&gate.workstream_id)
                    .ok_or(CampaignError::MissingWorkstream)?;
                if evidence.source_sha != stream.head_sha {
                    return Err(CampaignError::StaleEvidence);
                }
            }
            if gate.required {
                if gate.evidence_ids.is_empty() {
                    return Err(CampaignError::MissingRequiredEvidence);
                }
                if gate.evidence_ids.iter().any(|id| {
                    self.evidence
                        .iter()
                        .find(|item| item.id == *id)
                        .is_none_or(|item| item.gate_state != GateState::Pass)
                }) {
                    return Err(CampaignError::RequiredGateNotPassed);
                }
            }
        }

        let mut decision_ids = BTreeSet::new();
        for decision in &self.decisions {
            required(&decision.workstream_id, "decision workstream id")?;
            required(&decision.rationale, "decision rationale")
                .map_err(|_| CampaignError::DecisionRationaleRequired)?;
            if self.workstream(&decision.workstream_id).is_none() {
                return Err(CampaignError::MissingWorkstream);
            }
            if !decision_ids.insert(decision.workstream_id.as_str()) {
                return Err(CampaignError::DuplicateDecision);
            }
            if decision.decision == TectDecision::Accept
                && !self.required_gates_passed(&decision.workstream_id)
            {
                return Err(CampaignError::InvalidAcceptDecision);
            }
        }
        Ok(())
    }

    pub fn workstream(&self, id: &str) -> Option<&Workstream> {
        self.workstreams.iter().find(|stream| stream.id == id)
    }

    pub fn required_gates_passed(&self, workstream_id: &str) -> bool {
        let required_gates: Vec<&Gate> = self
            .gates
            .iter()
            .filter(|gate| gate.workstream_id == workstream_id && gate.required)
            .collect();
        !required_gates.is_empty()
            && required_gates.iter().all(|gate| {
                !gate.evidence_ids.is_empty()
                    && gate.evidence_ids.iter().all(|id| {
                        self.evidence.iter().any(|item| {
                            item.id == *id
                                && item.workstream_id == workstream_id
                                && item.gate_state == GateState::Pass
                                && self
                                    .workstream(workstream_id)
                                    .is_some_and(|stream| item.source_sha == stream.head_sha)
                        })
                    })
            })
    }
}

fn required(value: &str, field: &'static str) -> Result<(), CampaignError> {
    if value.trim().is_empty() {
        Err(CampaignError::EmptyField(field))
    } else {
        Ok(())
    }
}

fn validate_commit(value: &str) -> Result<(), CampaignError> {
    if value.len() != 40
        || !value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
    {
        Err(CampaignError::InvalidCommitSha)
    } else {
        Ok(())
    }
}

fn validate_digest(value: &str) -> Result<(), CampaignError> {
    if value.len() != 64 || !value.bytes().all(|byte| byte.is_ascii_hexdigit()) {
        Err(CampaignError::InvalidArtifactDigest)
    } else {
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sha(ch: char) -> String {
        ch.to_string().repeat(40)
    }

    fn campaign() -> Campaign {
        Campaign {
            schema: CAMPAIGN_SCHEMA.into(),
            id: "dual-pr-test".into(),
            workstreams: vec![
                Workstream {
                    id: "pr-1122".into(),
                    pull_request: 1122,
                    kind: WorkstreamKind::ActivePullRequest,
                    pr_state: PullRequestState::Draft,
                    head_sha: sha('a'),
                    merge_commit_sha: None,
                },
                Workstream {
                    id: "pr-978".into(),
                    pull_request: 978,
                    kind: WorkstreamKind::HistoricalBaseline,
                    pr_state: PullRequestState::Merged,
                    head_sha: sha('b'),
                    merge_commit_sha: Some(sha('c')),
                },
            ],
            evidence: vec![
                EvidenceRecord {
                    id: "a-rust".into(),
                    workstream_id: "pr-1122".into(),
                    source_sha: sha('a'),
                    evidence_type: "exact-head-ci".into(),
                    gate_state: GateState::Pass,
                    artifact_sha256: Some("c".repeat(64)),
                },
                EvidenceRecord {
                    id: "b-drat".into(),
                    workstream_id: "pr-978".into(),
                    source_sha: sha('b'),
                    evidence_type: "historical-regression".into(),
                    gate_state: GateState::Pass,
                    artifact_sha256: Some("d".repeat(64)),
                },
            ],
            gates: vec![
                Gate {
                    id: "a-gate".into(),
                    workstream_id: "pr-1122".into(),
                    required: true,
                    evidence_ids: vec!["a-rust".into()],
                },
                Gate {
                    id: "b-gate".into(),
                    workstream_id: "pr-978".into(),
                    required: true,
                    evidence_ids: vec!["b-drat".into()],
                },
            ],
            decisions: vec![],
        }
    }

    #[test]
    fn validates_isolated_active_and_historical_workstreams() {
        assert_eq!(campaign().validate(), Ok(()));
    }

    #[test]
    fn rejects_cross_workstream_evidence_even_when_it_passed() {
        let mut c = campaign();
        c.gates[0].evidence_ids = vec!["b-drat".into()];
        assert_eq!(c.validate(), Err(CampaignError::CrossWorkstreamEvidence));
    }

    #[test]
    fn rejects_stale_exact_head_evidence() {
        let mut c = campaign();
        c.evidence[0].source_sha = sha('e');
        assert_eq!(c.validate(), Err(CampaignError::StaleEvidence));
    }

    #[test]
    fn rejects_historical_pr_as_open_repair_target() {
        let mut c = campaign();
        c.workstreams[1].pr_state = PullRequestState::Open;
        assert_eq!(
            c.validate(),
            Err(CampaignError::HistoricalTargetMustBeMerged)
        );
    }

    #[test]
    fn historical_baseline_requires_actual_merge_commit_identity() {
        let mut c = campaign();
        c.workstreams[1].merge_commit_sha = None;
        assert_eq!(
            c.validate(),
            Err(CampaignError::MissingHistoricalMergeCommit)
        );
    }

    #[test]
    fn rejects_malformed_historical_merge_commit_sha() {
        let mut c = campaign();
        c.workstreams[1].merge_commit_sha = Some("A".repeat(40));
        assert_eq!(c.validate(), Err(CampaignError::InvalidCommitSha));
    }

    #[test]
    fn active_workstream_cannot_claim_a_merge_commit() {
        let mut c = campaign();
        c.workstreams[0].merge_commit_sha = Some(sha('d'));
        assert_eq!(
            c.validate(),
            Err(CampaignError::ActiveWorkstreamHasMergeCommit)
        );
    }

    #[test]
    fn rejects_acceptance_when_required_gate_is_pending() {
        let mut c = campaign();
        c.evidence[0].gate_state = GateState::Pending;
        c.decisions.push(WorkstreamDecision {
            workstream_id: "pr-1122".into(),
            decision: TectDecision::Accept,
            rationale: "Attempted acceptance".into(),
        });
        assert_eq!(c.validate(), Err(CampaignError::RequiredGateNotPassed));
    }

    #[test]
    fn accepts_workstream_decisions_independently_only_after_its_gates_pass() {
        let mut c = campaign();
        c.decisions.push(WorkstreamDecision {
            workstream_id: "pr-1122".into(),
            decision: TectDecision::Accept,
            rationale: "All required PR 1122 gates pass at the pinned head.".into(),
        });
        assert_eq!(c.validate(), Ok(()));
    }

    #[test]
    fn refuses_acceptance_when_no_required_gates_are_defined() {
        let mut c = campaign();
        c.gates.clear();
        c.decisions.push(WorkstreamDecision {
            workstream_id: "pr-1122".into(),
            decision: TectDecision::Accept,
            rationale: "No gates were configured".into(),
        });
        assert_eq!(c.validate(), Err(CampaignError::InvalidAcceptDecision));
    }

    #[test]
    fn optional_unestablished_research_gate_does_not_block_required_contract_gates() {
        let mut c = campaign();
        c.evidence.push(EvidenceRecord {
            id: "a-refinement-theorem".into(),
            workstream_id: "pr-1122".into(),
            source_sha: sha('a'),
            evidence_type: "formal-proof".into(),
            gate_state: GateState::NotEstablished,
            artifact_sha256: None,
        });
        c.gates.push(Gate {
            id: "a-refinement-theorem-gate".into(),
            workstream_id: "pr-1122".into(),
            required: false,
            evidence_ids: vec!["a-refinement-theorem".into()],
        });
        assert_eq!(c.validate(), Ok(()));
    }

    #[test]
    fn rejects_duplicate_evidence_and_duplicate_gate_references() {
        let mut c = campaign();
        c.evidence.push(c.evidence[0].clone());
        assert_eq!(c.validate(), Err(CampaignError::DuplicateEvidence));
        let mut c = campaign();
        c.gates[0].evidence_ids.push("a-rust".into());
        assert_eq!(c.validate(), Err(CampaignError::DuplicateEvidenceReference));
    }
}
