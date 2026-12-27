//! Commit-bound assurance state machine. This crate records evidence; it does
//! not infer proof validity from a successful process exit.
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum Gate {
    RepositoryIdentity,
    CleanRoomReproduction,
    LeanFormal,
    RustValidation,
    Adversarial,
    Differential,
    AxiomAudit,
    Governance,
}
impl Gate {
    pub const ALL: [Gate; 8] = [
        Gate::RepositoryIdentity, Gate::CleanRoomReproduction, Gate::LeanFormal,
        Gate::RustValidation, Gate::Adversarial, Gate::Differential,
        Gate::AxiomAudit, Gate::Governance,
    ];
    pub fn id(self) -> &'static str {
        match self {
            Gate::RepositoryIdentity => "repository_identity",
            Gate::CleanRoomReproduction => "clean_room_reproduction",
            Gate::LeanFormal => "lean_formal",
            Gate::RustValidation => "rust_validation",
            Gate::Adversarial => "adversarial",
            Gate::Differential => "differential",
            Gate::AxiomAudit => "axiom_audit",
            Gate::Governance => "governance",
        }
    }
    pub fn weight(self) -> u8 {
        match self {
            Gate::RepositoryIdentity => 10,
            Gate::CleanRoomReproduction => 15,
            Gate::LeanFormal => 15,
            Gate::RustValidation => 10,
            Gate::Adversarial => 15,
            Gate::Differential => 10,
            Gate::AxiomAudit => 10,
            Gate::Governance => 15,
        }
    }
    pub fn critical(self) -> bool { true }
}
impl std::str::FromStr for Gate {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        Self::ALL.into_iter().find(|g| g.id() == s).ok_or_else(|| format!("unknown gate: {s}"))
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Status { Pass, Fail, Blocked, Pending }
#[derive(Clone, Debug)]
pub struct Evidence {
    pub gate: Gate,
    pub commit: String,
    pub agent: String,
    pub command: String,
    pub exit_code: Option<i32>,
    pub artifact: String,
    pub independent: bool,
    pub status: Status,
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Decision { Pending, Blocked, NotPassed, EligibleForGovernance, Certified }
#[derive(Clone, Debug)]
pub struct Assessment {
    pub expected_commit: String,
    records: BTreeMap<Gate, Evidence>,
}
impl Assessment {
    pub fn new(commit: impl Into<String>) -> Result<Self, String> {
        let commit = commit.into();
        if commit.len() != 40 || !commit.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err("expected a full 40-character Git commit SHA".into());
        }
        Ok(Self { expected_commit: commit.to_ascii_lowercase(), records: BTreeMap::new() })
    }
    pub fn record(&mut self, e: Evidence) -> Result<(), String> {
        if e.commit.to_ascii_lowercase() != self.expected_commit {
            return Err(format!("stale evidence for {}: expected {}, got {}", e.gate.id(), self.expected_commit, e.commit));
        }
        if e.agent.trim().is_empty() || e.command.trim().is_empty() {
            return Err("agent and command must be recorded".into());
        }
        if e.status == Status::Pass && (e.exit_code != Some(0) || e.artifact.trim().is_empty()) {
            return Err("PASS requires exit_code=0 and a retained artifact path".into());
        }
        if e.independent && e.agent.trim().is_empty() {
            return Err("independent evidence requires an identified agent".into());
        }
        self.records.insert(e.gate, e);
        Ok(())
    }
    pub fn score(&self) -> u8 {
        let earned: u16 = self.records.values().filter(|e| e.status == Status::Pass)
            .map(|e| e.gate.weight() as u16).sum();
        earned.min(100) as u8
    }
    pub fn missing(&self) -> Vec<Gate> {
        Gate::ALL.into_iter().filter(|g| self.records.get(g).map(|e| &e.status) != Some(&Status::Pass)).collect()
    }
    pub fn decision(&self) -> Decision {
        if self.records.values().any(|e| e.status == Status::Fail || e.status == Status::Blocked) {
            return Decision::NotPassed;
        }
        if !self.missing().is_empty() { return Decision::Pending; }
        let independent = [Gate::CleanRoomReproduction, Gate::Adversarial, Gate::Differential, Gate::Governance]
            .iter().all(|g| self.records.get(g).map(|e| e.independent && e.status == Status::Pass).unwrap_or(false));
        if !independent { return Decision::Blocked; }
        if self.records.get(&Gate::Governance).map(|e| e.status == Status::Pass && e.independent).unwrap_or(false) {
            Decision::Certified
        } else { Decision::EligibleForGovernance }
    }
    pub fn records(&self) -> &BTreeMap<Gate, Evidence> { &self.records }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Event {
    HeadChanged, LeanFailure, TestFailure, ParserDisagreement, AuditIncomplete,
    ArtifactMissing, AgentDisagreement, EnvironmentMismatch, RepairChangesAssumptions,
    AllGatesPassed, NoSafeRepair,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Response { InvalidateAndRestart, FreezeAndDiagnose, PreserveCounterexample,
    BlockAndAudit, ReproduceArtifact, IndependentAdjudication, CompareEnvironment,
    RequireMathematicalReview, SubmitGovernance, StopAndEscalate }
pub fn response_for(event: Event) -> Response {
    match event {
        Event::HeadChanged => Response::InvalidateAndRestart,
        Event::LeanFailure | Event::TestFailure => Response::FreezeAndDiagnose,
        Event::ParserDisagreement => Response::PreserveCounterexample,
        Event::AuditIncomplete => Response::BlockAndAudit,
        Event::ArtifactMissing => Response::ReproduceArtifact,
        Event::AgentDisagreement => Response::IndependentAdjudication,
        Event::EnvironmentMismatch => Response::CompareEnvironment,
        Event::RepairChangesAssumptions => Response::RequireMathematicalReview,
        Event::AllGatesPassed => Response::SubmitGovernance,
        Event::NoSafeRepair => Response::StopAndEscalate,
    }
}

pub fn validate_independence(agents: &[String]) -> Result<(), String> {
    let mut seen = BTreeSet::new();
    for a in agents {
        if a.trim().is_empty() || !seen.insert(a.trim().to_ascii_lowercase()) {
            return Err("independent gates must use distinct, non-empty agent identities".into());
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn sha() -> String { "a".repeat(40) }
    fn ev(gate: Gate, status: Status) -> Evidence {
        Evidence { gate, commit: sha(), agent: format!("agent-{}", gate.id()),
            command: "test-command".into(), exit_code: Some(0), artifact: "evidence.log".into(),
            independent: true, status }
    }
    #[test] fn rejects_stale_commit() {
        let mut a = Assessment::new(sha()).unwrap();
        let mut e = ev(Gate::LeanFormal, Status::Pass); e.commit = "b".repeat(40);
        assert!(a.record(e).unwrap_err().contains("stale evidence"));
    }
    #[test] fn pass_requires_retained_artifact_and_zero_exit() {
        let mut a = Assessment::new(sha()).unwrap();
        let mut e = ev(Gate::LeanFormal, Status::Pass); e.artifact.clear();
        assert!(a.record(e).is_err());
    }
    #[test] fn cannot_certify_with_missing_gates() {
        let mut a = Assessment::new(sha()).unwrap();
        a.record(ev(Gate::LeanFormal, Status::Pass)).unwrap();
        assert_eq!(a.decision(), Decision::Pending);
        assert_eq!(a.score(), 15);
    }
    #[test] fn all_gates_and_independent_governance_required() {
        let mut a = Assessment::new(sha()).unwrap();
        for g in Gate::ALL { a.record(ev(g, Status::Pass)).unwrap(); }
        assert_eq!(a.score(), 100);
        assert_eq!(a.decision(), Decision::Certified);
    }
    #[test] fn independence_rejects_shared_agent_identity() {
        assert!(validate_independence(&["same".into(), "SAME".into()]).is_err());
    }
    #[test] fn eventuality_matrix_is_total_for_declared_events() {
        for e in [Event::HeadChanged, Event::LeanFailure, Event::TestFailure,
            Event::ParserDisagreement, Event::AuditIncomplete, Event::ArtifactMissing,
            Event::AgentDisagreement, Event::EnvironmentMismatch,
            Event::RepairChangesAssumptions, Event::AllGatesPassed, Event::NoSafeRepair] {
            let _ = response_for(e);
        }
        assert_eq!(response_for(Event::HeadChanged), Response::InvalidateAndRestart);
    }
}
