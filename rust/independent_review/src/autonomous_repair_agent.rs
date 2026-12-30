//! Dual-target autonomous repair orchestration contracts.
//!
//! This module models and validates the agent's fail-closed workflow. It does
//! not itself call GitHub, execute CI, or claim that a repair was verified.
//! External adapters must supply exact-head observations and evidence receipts.
use serde_json::{json, Value};

pub const AGENT_SCHEMA: &str = "imia.autonomous_repair_plan.v1";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Target {
    Pr1122Historical,
    Pr978Historical,
}

impl Target {
    pub fn pr_number(self) -> u32 {
        match self {
            Self::Pr1122Historical => 1122,
            Self::Pr978Historical => 978,
        }
    }

    pub fn scope(self) -> &'static str {
        match self {
            Self::Pr1122Historical => {
                "merged Rust/Lean JSON wire-contract differential corpus and E12 evidence baseline"
            },
            Self::Pr978Historical => "merged DRAT checker regression and assurance baseline",
        }
    }

    pub fn is_mutable(self) -> bool {
        false
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Phase {
    Observe,
    Diagnose,
    Plan,
    Repair,
    Verify,
    Govern,
    Preserve,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EvidenceState {
    NotRun,
    Pending,
    Passed,
    Failed,
    Inconclusive,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Gate {
    pub name: &'static str,
    pub state: EvidenceState,
    pub exact_head: Option<String>,
    pub run_id: Option<u64>,
    pub detail: &'static str,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TargetPlan {
    pub target: Target,
    pub observed_head: String,
    pub phase: Phase,
    pub gates: Vec<Gate>,
    pub mutation_allowed: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AgentError {
    InvalidSha,
    HistoricalTargetMutation,
    HeadMismatch,
    GateNotPassed,
    InvalidTransition,
    MissingRunIdentity,
}

fn valid_sha(value: &str) -> bool {
    value.len() == 40 && value.bytes().all(|b| b.is_ascii_hexdigit())
}

impl TargetPlan {
    pub fn new(target: Target, observed_head: impl Into<String>) -> Result<Self, AgentError> {
        let observed_head = observed_head.into();
        if !valid_sha(&observed_head) {
            return Err(AgentError::InvalidSha);
        }
        let gates = match target {
            Target::Pr1122Historical => vec![
                Gate {
                    name: "rust_wire_contract",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "production Serde types and shared finite corpus",
                },
                Gate {
                    name: "lean_json_decoder",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "Lean byte decoder and duplicate-key rejection",
                },
                Gate {
                    name: "cross_language_semantics",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "same input corpus and verdicts in Rust and Lean",
                },
                Gate {
                    name: "formal_scope_audit",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "axiom and semantic boundary audit",
                },
                Gate {
                    name: "independent_reproduction",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "clean checkout reproduction of this exact PR head",
                },
            ],
            Target::Pr978Historical => vec![
                Gate {
                    name: "merged_head_provenance",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "historical PR head and merge commit identity",
                },
                Gate {
                    name: "dimacs_and_drat_regression",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "DIMACS bounds, RUP/RAT, deletion, malformed proof regressions",
                },
                Gate {
                    name: "independent_checker",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "pinned independent checker comparison",
                },
                Gate {
                    name: "formal_refinement_boundary",
                    state: EvidenceState::NotRun,
                    exact_head: None,
                    run_id: None,
                    detail: "Lean correspondence limits and unresolved proof obligations",
                },
            ],
        };
        Ok(Self {
            target,
            observed_head,
            phase: Phase::Observe,
            gates,
            mutation_allowed: target.is_mutable(),
        })
    }

    pub fn record_gate(
        &mut self,
        name: &str,
        state: EvidenceState,
        tested_head: &str,
        run_id: Option<u64>,
    ) -> Result<(), AgentError> {
        if !valid_sha(tested_head) {
            return Err(AgentError::InvalidSha);
        }
        if tested_head != self.observed_head {
            return Err(AgentError::HeadMismatch);
        }
        if matches!(state, EvidenceState::Passed | EvidenceState::Failed) && run_id.is_none() {
            return Err(AgentError::MissingRunIdentity);
        }
        let gate = self
            .gates
            .iter_mut()
            .find(|gate| gate.name == name)
            .ok_or(AgentError::GateNotPassed)?;
        gate.state = state;
        gate.exact_head = Some(tested_head.to_owned());
        gate.run_id = run_id;
        Ok(())
    }

    pub fn advance(&mut self, next: Phase) -> Result<(), AgentError> {
        let allowed = matches!(
            (self.phase, next),
            (Phase::Observe, Phase::Diagnose)
                | (Phase::Diagnose, Phase::Plan)
                | (Phase::Plan, Phase::Repair)
                | (Phase::Repair, Phase::Verify)
                | (Phase::Verify, Phase::Govern)
                | (Phase::Govern, Phase::Preserve)
        );
        if !allowed {
            return Err(AgentError::InvalidTransition);
        }
        if next == Phase::Repair && !self.mutation_allowed {
            return Err(AgentError::HistoricalTargetMutation);
        }
        if next == Phase::Govern && self.gates.iter().any(|g| g.state != EvidenceState::Passed) {
            return Err(AgentError::GateNotPassed);
        }
        self.phase = next;
        Ok(())
    }

    pub fn report(&self) -> Value {
        let gates: Vec<Value> = self
            .gates
            .iter()
            .map(|g| {
                json!({
                    "name": g.name,
                    "state": format!("{:?}", g.state).to_uppercase(),
                    "exact_head": g.exact_head,
                    "run_id": g.run_id,
                    "detail": g.detail
                })
            })
            .collect();
        json!({
            "schema": AGENT_SCHEMA,
            "target_pr": self.target.pr_number(),
            "scope": self.target.scope(),
            "head_sha": self.observed_head,
            "phase": format!("{:?}", self.phase).to_uppercase(),
            "mutation_allowed": self.mutation_allowed,
            "acceptance": if self.gates.iter().all(|g| g.state == EvidenceState::Passed) { "ELIGIBLE_FOR_GOVERNANCE_REVIEW" } else { "BLOCKED_OR_PENDING" },
            "gates": gates,
            "claim_boundary": "CI success is not a mathematical proof; independent reproduction and formal proof are separate evidence classes."
        })
    }
}

pub fn dual_target_plan(pr1122_head: &str, pr978_head: &str) -> Result<Value, AgentError> {
    let historical_1122 = TargetPlan::new(Target::Pr1122Historical, pr1122_head)?;
    let historical = TargetPlan::new(Target::Pr978Historical, pr978_head)?;
    Ok(json!({
        "schema": AGENT_SCHEMA,
        "execution_model": "parallel_isolated_workspaces_shared_policy",
        "targets": [historical_1122.report(), historical.report()],
        "invariant": "evidence and acceptance decisions are isolated by PR and exact commit"
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    const HEAD_A: &str = "97c761f321c940a6aa4a6c5eead7951120bb5fa1";
    const HEAD_B: &str = "94c51577096e3a07c1ea9e6a74b6762c6874b9a0";

    #[test]
    fn dual_plan_keeps_pr_evidence_separate() {
        let plan = dual_target_plan(HEAD_A, HEAD_B).unwrap();
        assert_eq!(plan["targets"][0]["target_pr"], 1122);
        assert_eq!(plan["targets"][1]["target_pr"], 978);
        assert_eq!(plan["targets"][0]["head_sha"], HEAD_A);
        assert_eq!(plan["targets"][1]["head_sha"], HEAD_B);
        assert_eq!(plan["targets"][0]["mutation_allowed"], false);
        assert_eq!(plan["targets"][1]["mutation_allowed"], false);
    }

    #[test]
    fn merged_pr_baselines_cannot_enter_repair_phase() {
        for (target, head) in [
            (Target::Pr1122Historical, HEAD_A),
            (Target::Pr978Historical, HEAD_B),
        ] {
            let mut plan = TargetPlan::new(target, head).unwrap();
            plan.advance(Phase::Diagnose).unwrap();
            plan.advance(Phase::Plan).unwrap();
            assert_eq!(
                plan.advance(Phase::Repair),
                Err(AgentError::HistoricalTargetMutation)
            );
        }
    }

    #[test]
    fn stale_head_evidence_is_rejected() {
        let mut plan = TargetPlan::new(Target::Pr1122Historical, HEAD_A).unwrap();
        assert_eq!(
            plan.record_gate(
                "rust_wire_contract",
                EvidenceState::Passed,
                HEAD_B,
                Some(123)
            ),
            Err(AgentError::HeadMismatch)
        );
    }

    #[test]
    fn passing_gate_requires_run_identity() {
        let mut plan = TargetPlan::new(Target::Pr1122Historical, HEAD_A).unwrap();
        assert_eq!(
            plan.record_gate("rust_wire_contract", EvidenceState::Passed, HEAD_A, None),
            Err(AgentError::MissingRunIdentity)
        );
    }

    #[test]
    fn historical_baseline_cannot_be_repaired_to_reach_governance() {
        let mut plan = TargetPlan::new(Target::Pr1122Historical, HEAD_A).unwrap();
        plan.advance(Phase::Diagnose).unwrap();
        plan.advance(Phase::Plan).unwrap();
        assert_eq!(
            plan.advance(Phase::Repair),
            Err(AgentError::HistoricalTargetMutation)
        );
    }
}
