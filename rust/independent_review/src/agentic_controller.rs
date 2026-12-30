//! Fail-closed contracts for the IMIA agentic repair controller.
//! This module models task state and exact-head evidence. It does not execute
//! GitHub actions, generate patches, authenticate remote identities, or approve
//! consequential actions.
use std::collections::BTreeSet;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EvidenceOutcome {
    Pass,
    Fail,
    Inconclusive,
    NotRun,
    Blocked,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AgentState {
    Discovered,
    Baselined,
    Diagnosed,
    PlanApproved,
    Patched,
    FocusedTested,
    ExactHeadCi,
    IndependentlyReproduced,
    GovernanceReview,
    AcceptForReview,
    Reject,
    Revalidate,
    Escalate,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TgaDimension {
    Structural,
    Relational,
    Functional,
    Dependency,
    Temporal,
    Causal,
    Constraint,
    Epistemic,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EvidenceRecord {
    pub evidence_id: String,
    pub repository: String,
    pub work_item: String,
    pub source_commit: String,
    pub command: String,
    pub toolchain: String,
    pub artifact_sha256: String,
    pub outcome: EvidenceOutcome,
    pub independent_reproduction: bool,
    pub limitations: Vec<String>,
}

impl EvidenceRecord {
    pub fn validate(&self) -> Result<(), &'static str> {
        if self.evidence_id.trim().is_empty()
            || self.repository.trim().is_empty()
            || self.work_item.trim().is_empty()
            || self.command.trim().is_empty()
            || self.toolchain.trim().is_empty()
        {
            return Err("required evidence identity or provenance field is empty");
        }
        if !is_lower_hex(&self.source_commit, 40) {
            return Err("source_commit must be a lowercase full Git SHA");
        }
        if !is_lower_hex(&self.artifact_sha256, 64) {
            return Err("artifact_sha256 must be a lowercase SHA-256 digest");
        }
        Ok(())
    }

    /// Evidence is current only when it is bound to the exact inspected head.
    pub fn matches_head(&self, expected_head: &str) -> bool {
        is_lower_hex(expected_head, 40) && self.source_commit == expected_head
    }

    pub fn can_satisfy_required_gate(&self, expected_head: &str) -> bool {
        self.validate().is_ok()
            && self.matches_head(expected_head)
            && self.outcome == EvidenceOutcome::Pass
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Gap {
    pub dimension: TgaDimension,
    pub requirement_id: String,
    pub description: String,
    pub missing_evidence: Vec<String>,
    pub status: EvidenceOutcome,
}

impl Gap {
    pub fn validate(&self) -> Result<(), &'static str> {
        if self.requirement_id.trim().is_empty() || self.description.trim().is_empty() {
            return Err("gap requirement and description are required");
        }
        let mut ids = BTreeSet::new();
        if self.missing_evidence.iter().any(|item| {
            item.trim().is_empty() || !ids.insert(item)
        }) {
            return Err("missing evidence references must be non-empty and unique");
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RepairTask {
    pub work_item: String,
    pub inspected_head: String,
    pub state: AgentState,
    pub gaps: Vec<Gap>,
    pub evidence: Vec<EvidenceRecord>,
    pub human_authorization_for_consequential_action: bool,
}

impl RepairTask {
    pub fn validate(&self) -> Result<(), &'static str> {
        if self.work_item.trim().is_empty() {
            return Err("work_item is required");
        }
        if !is_lower_hex(&self.inspected_head, 40) {
            return Err("inspected_head must be a lowercase full Git SHA");
        }
        for gap in &self.gaps {
            gap.validate()?;
        }
        for record in &self.evidence {
            record.validate()?;
            if record.work_item != self.work_item {
                return Err("evidence work_item does not match task");
            }
        }
        Ok(())
    }

    /// A gate passes only when every required evidence record is PASS at this
    /// exact head. Empty evidence is not treated as a vacuous pass.
    pub fn exact_head_gate_passes(&self, required_ids: &[&str]) -> bool {
        if required_ids.is_empty() {
            return false;
        }
        required_ids.iter().all(|required_id| {
            self.evidence.iter().any(|record| {
                record.evidence_id == *required_id
                    && record.can_satisfy_required_gate(&self.inspected_head)
            })
        })
    }

    /// Apply only explicitly allowed workflow transitions. Terminal governance
    /// decisions cannot be silently reversed; a new task/revalidation is needed.
    pub fn transition(&mut self, next: AgentState) -> Result<(), &'static str> {
        use AgentState::*;
        let allowed = matches!(
            (self.state, next),
            (Discovered, Baselined)
                | (Baselined, Diagnosed)
                | (Diagnosed, PlanApproved)
                | (PlanApproved, Patched)
                | (Patched, FocusedTested)
                | (FocusedTested, ExactHeadCi)
                | (ExactHeadCi, IndependentlyReproduced)
                | (IndependentlyReproduced, GovernanceReview)
                | (GovernanceReview, AcceptForReview)
                | (GovernanceReview, Reject)
                | (GovernanceReview, Revalidate)
                | (GovernanceReview, Escalate)
                | (ExactHeadCi, Revalidate)
                | (IndependentlyReproduced, Revalidate)
                | (Diagnosed, Escalate)
                | (PlanApproved, Escalate)
        );
        if !allowed {
            return Err("invalid agent state transition");
        }
        if next == AcceptForReview
            && !self.human_authorization_for_consequential_action
        {
            // Acceptance here means acceptance for human review, not merge. This
            // flag is deliberately not required for that safe terminal state.
        }
        self.state = next;
        Ok(())
    }

    /// Merge/approval/claim-promotion are never actions of this controller.
    pub fn consequential_action_allowed(&self) -> bool {
        self.human_authorization_for_consequential_action
    }
}

fn is_lower_hex(value: &str, length: usize) -> bool {
    value.len() == length
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn evidence(outcome: EvidenceOutcome, source_commit: &str) -> EvidenceRecord {
        EvidenceRecord {
            evidence_id: "lean-fixture".into(),
            repository: "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture".into(),
            work_item: "PR-1122".into(),
            source_commit: source_commit.into(),
            command: "lake env lean --run fixture.lean".into(),
            toolchain: "leanprover/lean4:pinned".into(),
            artifact_sha256: "b".repeat(64),
            outcome,
            independent_reproduction: false,
            limitations: vec!["finite corpus only".into()],
        }
    }

    #[test]
    fn rejects_stale_head_evidence() {
        let task = RepairTask {
            work_item: "PR-1122".into(),
            inspected_head: "a".repeat(40),
            state: AgentState::ExactHeadCi,
            gaps: vec![],
            evidence: vec![evidence(EvidenceOutcome::Pass, &"c".repeat(40))],
            human_authorization_for_consequential_action: false,
        };
        assert!(!task.exact_head_gate_passes(&["lean-fixture"]));
    }

    #[test]
    fn only_exact_head_pass_evidence_satisfies_gate() {
        let task = RepairTask {
            work_item: "PR-1122".into(),
            inspected_head: "a".repeat(40),
            state: AgentState::ExactHeadCi,
            gaps: vec![],
            evidence: vec![evidence(EvidenceOutcome::Pass, &"a".repeat(40))],
            human_authorization_for_consequential_action: false,
        };
        assert!(task.exact_head_gate_passes(&["lean-fixture"]));
    }

    #[test]
    fn fail_and_not_run_never_satisfy_gate() {
        for outcome in [EvidenceOutcome::Fail, EvidenceOutcome::NotRun, EvidenceOutcome::Inconclusive, EvidenceOutcome::Blocked] {
            let task = RepairTask {
                work_item: "PR-1122".into(),
                inspected_head: "a".repeat(40),
                state: AgentState::ExactHeadCi,
                gaps: vec![],
                evidence: vec![evidence(outcome, &"a".repeat(40))],
                human_authorization_for_consequential_action: false,
            };
            assert!(!task.exact_head_gate_passes(&["lean-fixture"]));
        }
    }

    #[test]
    fn empty_required_gate_is_not_a_pass() {
        let task = RepairTask {
            work_item: "PR-1122".into(),
            inspected_head: "a".repeat(40),
            state: AgentState::ExactHeadCi,
            gaps: vec![],
            evidence: vec![],
            human_authorization_for_consequential_action: false,
        };
        assert!(!task.exact_head_gate_passes(&[]));
    }

    #[test]
    fn transition_graph_rejects_skipping_diagnosis() {
        let mut task = RepairTask {
            work_item: "PR-978".into(),
            inspected_head: "a".repeat(40),
            state: AgentState::Discovered,
            gaps: vec![],
            evidence: vec![],
            human_authorization_for_consequential_action: false,
        };
        assert_eq!(task.transition(AgentState::Patched), Err("invalid agent state transition"));
        assert_eq!(task.state, AgentState::Discovered);
    }

    #[test]
    fn validates_evidence_sha_and_commit() {
        let mut record = evidence(EvidenceOutcome::Pass, &"a".repeat(40));
        assert!(record.validate().is_ok());
        record.artifact_sha256 = "not-a-digest".into();
        assert!(record.validate().is_err());
    }

    #[test]
    fn rejects_cross_work_item_evidence() {
        let task = RepairTask {
            work_item: "PR-1122".into(),
            inspected_head: "a".repeat(40),
            state: AgentState::Baselined,
            gaps: vec![],
            evidence: vec![EvidenceRecord {
                work_item: "PR-978".into(),
                ..evidence(EvidenceOutcome::Pass, &"a".repeat(40))
            }],
            human_authorization_for_consequential_action: false,
        };
        assert!(task.validate().is_err());
    }
}
