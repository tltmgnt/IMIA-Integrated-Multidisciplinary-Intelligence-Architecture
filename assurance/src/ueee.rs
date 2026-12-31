//! Universal Eventuality Execution Engine (UEEE).
//!
//! This is the typed execution boundary for the 140 UEE matrix scenarios and
//! canonical E001-E160 registry. It does not infer implementation coverage from
//! catalogue membership. Each executable binding must be registered explicitly,
//! and every receipt must be persisted by the caller through ResearchEventStore.
//! Independent review is recorded as evidence eligibility only; TECT-X remains
//! the sole governance authority.
use std::collections::{BTreeMap, BTreeSet};

pub const MATRIX_SCENARIO_COUNT: usize = 140;
pub const CANONICAL_EVENT_COUNT: usize = 160;
pub const TOTAL_SCENARIO_COUNT: usize = MATRIX_SCENARIO_COUNT + CANONICAL_EVENT_COUNT;

#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct ScenarioId { pub family: ScenarioFamilyKey, pub value: String }

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum ScenarioFamilyKey { Matrix140, Canonical160 }

impl ScenarioId {
    pub fn parse(value: &str) -> Result<Self, String> {
        let bytes = value.as_bytes();
        if bytes.len() == 4 && bytes[0] == b'E' && bytes[1..].iter().all(u8::is_ascii_digit) {
            let n = value[1..].parse::<usize>().map_err(|_| "invalid canonical event ID")?;
            if (1..=CANONICAL_EVENT_COUNT).contains(&n) && value == format!("E{n:03}") {
                return Ok(Self { family: ScenarioFamilyKey::Canonical160, value: value.into() });
            }
        }
        if bytes.len() == 3 && bytes[1..].iter().all(u8::is_ascii_digit) {
            let n = value[1..].parse::<usize>().map_err(|_| "invalid matrix scenario ID")?;
            let domain_ok = matches!(bytes[0], b'A'..=b'L') && (1..=10).contains(&n);
            let cross_ok = bytes[0] == b'X' && (1..=20).contains(&n);
            if domain_ok || cross_ok {
                return Ok(Self { family: ScenarioFamilyKey::Matrix140, value: value.into() });
            }
        }
        Err(format!("unknown or malformed eventuality identifier: {value}"))
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ExecutionDisposition { Handled, Rejected, Revalidate, Escalated, Blocked, Quarantined, HandlerFailed }

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LifecycleState {
    Intake, Investigating, Diagnosed, Planned, AuthorizationPending, Executing,
    Verifying, Reproducing, EvidenceReview, Revalidation, Accepted, HumanApproval,
    Merged, Rejected, Escalated, Blocked,
}

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct TransitionGuards {
    pub authorization_granted: bool,
    pub exact_head_current: bool,
    pub required_evidence_complete: bool,
    pub independent_reproduction_passed: bool,
    pub human_approval_granted: bool,
}

/// Validate one lifecycle edge. This is a state-transition contract, not a
/// persistence mechanism or proof that the supplied guard evidence is authentic.
pub fn validate_lifecycle_transition(
    from: LifecycleState,
    to: LifecycleState,
    guards: TransitionGuards,
) -> Result<(), String> {
    use LifecycleState::*;
    let allowed = matches!((from, to),
        (Intake, Investigating)
        | (Investigating, Diagnosed)
        | (Investigating, Blocked)
        | (Investigating, Escalated)
        | (Diagnosed, Planned)
        | (Diagnosed, Revalidation)
        | (Planned, AuthorizationPending)
        | (AuthorizationPending, Executing)
        | (AuthorizationPending, Blocked)
        | (AuthorizationPending, Escalated)
        | (Executing, Verifying)
        | (Executing, Blocked)
        | (Verifying, Reproducing)
        | (Verifying, Revalidation)
        | (Verifying, Blocked)
        | (Reproducing, EvidenceReview)
        | (Reproducing, Revalidation)
        | (Reproducing, Escalated)
        | (EvidenceReview, Accepted)
        | (EvidenceReview, Rejected)
        | (EvidenceReview, Revalidation)
        | (EvidenceReview, Escalated)
        | (EvidenceReview, Blocked)
        | (Accepted, HumanApproval)
        | (HumanApproval, Merged)
        | (HumanApproval, Blocked)
        | (Blocked, Investigating)
        | (Escalated, Investigating)
        | (Rejected, Revalidation)
    );
    if !allowed {
        return Err(format!("illegal lifecycle transition: {from:?} -> {to:?}"));
    }
    if to == Executing && !guards.authorization_granted {
        return Err("execution requires explicit host authorization".into());
    }
    if matches!(to, Verifying | Reproducing | EvidenceReview | Accepted | Merged)
        && !guards.exact_head_current {
        return Err("transition requires evidence bound to the exact current source head".into());
    }
    if matches!(to, Reproducing | EvidenceReview | Accepted)
        && !guards.required_evidence_complete {
        return Err("transition requires complete mandatory evidence".into());
    }
    if matches!(to, EvidenceReview | Accepted) && !guards.independent_reproduction_passed {
        return Err("transition requires successful independent reproduction".into());
    }
    if to == Merged && !guards.human_approval_granted {
        return Err("merge transition requires explicit human approval".into());
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RecoveryAction { None, RetrySameAttempt, CreateLinkedAttempt, Quarantine, Escalate, ManualReconciliation }

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ExecutionRequest {
    pub scenario_id: String,
    pub occurrence_id: String,
    pub source_commit: String,
    pub executor_id: String,
    pub environment_id: String,
    pub attempt: u32,
    pub evidence_refs: Vec<String>,
    pub preconditions_satisfied: bool,
    pub authorization_granted: bool,
    pub operation_idempotent: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct HandlerResult {
    pub disposition: ExecutionDisposition,
    pub summary: String,
    pub recovery: RecoveryAction,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ExecutionReceipt {
    pub scenario_id: String,
    pub occurrence_id: String,
    pub source_commit: String,
    pub handler_ref: Option<String>,
    pub executor_id: String,
    pub environment_id: String,
    pub attempt: u32,
    pub evidence_refs: Vec<String>,
    pub disposition: ExecutionDisposition,
    pub recovery: RecoveryAction,
    pub summary: String,
    pub promotion: &'static str,
}

pub trait ScenarioHandler {
    fn execute(&self, request: &ExecutionRequest) -> Result<HandlerResult, String>;
    fn recover(&self, request: &RecoveryRequest) -> Result<RecoveryAction, String>;
}

struct HandlerBinding<'a> { handler_ref: String, handler: &'a dyn ScenarioHandler }

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RecoveryRequest {
    pub scenario_id: String,
    pub original_occurrence_id: String,
    pub recovery_occurrence_id: String,
    pub source_commit: String,
    pub executor_id: String,
    pub attempt: u32,
    pub original_attempt: u32,
    pub operation_idempotent: bool,
    pub linked_to_original: bool,
    pub evidence_refs: Vec<String>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IndependentReviewEvidence {
    pub scenario_id: String,
    pub source_commit: String,
    pub execution_id: String,
    pub executor_id: String,
    pub execution_environment: String,
    pub reviewer_id: String,
    pub review_environment: String,
    pub review_method: String,
    pub artifact_refs: Vec<String>,
    pub result_passed: bool,
}

impl IndependentReviewEvidence {
    /// Validates independence metadata and completeness; does not authorize acceptance.
    pub fn validate(&self, expected_commit: &str) -> Result<(), String> {
        ScenarioId::parse(&self.scenario_id)?;
        validate_commit(expected_commit)?;
        validate_commit(&self.source_commit)?;
        if self.source_commit != expected_commit { return Err("independent review is bound to a stale source commit".into()); }
        for (name, value) in [
            ("execution_id", &self.execution_id), ("executor_id", &self.executor_id),
            ("execution_environment", &self.execution_environment), ("reviewer_id", &self.reviewer_id),
            ("review_environment", &self.review_environment), ("review_method", &self.review_method),
        ] {
            if value.trim().is_empty() { return Err(format!("{name} is required")); }
        }
        if self.executor_id.eq_ignore_ascii_case(&self.reviewer_id) {
            return Err("independent reviewer must differ from the executor".into());
        }
        if self.execution_environment.eq_ignore_ascii_case(&self.review_environment) {
            return Err("independent review must use a separately identified environment".into());
        }
        if self.artifact_refs.is_empty() || self.artifact_refs.iter().any(|r| r.trim().is_empty()) {
            return Err("independent review requires retained artifact references".into());
        }
        if !self.result_passed { return Err("independent review did not pass; acceptance remains blocked".into()); }
        Ok(())
    }

    /// Passing this check makes evidence eligible for TECT-X review, never accepted.
    pub fn eligible_for_governance(&self, expected_commit: &str) -> Result<bool, String> {
        self.validate(expected_commit)?;
        Ok(true)
    }
}

pub struct UniversalEventualityExecutionEngine<'a> {
    expected_commit: String,
    handlers: BTreeMap<String, HandlerBinding<'a>>,
    used_occurrences: BTreeSet<String>,
}

impl<'a> UniversalEventualityExecutionEngine<'a> {
    pub fn new(expected_commit: impl Into<String>) -> Result<Self, String> {
        let expected_commit = expected_commit.into();
        validate_commit(&expected_commit)?;
        Ok(Self { expected_commit, handlers: BTreeMap::new(), used_occurrences: BTreeSet::new() })
    }

    pub fn register(
        &mut self, scenario_id: impl Into<String>, handler_ref: impl Into<String>,
        handler: &'a dyn ScenarioHandler,
    ) -> Result<(), String> {
        let id = scenario_id.into();
        ScenarioId::parse(&id)?;
        let reference = handler_ref.into();
        if reference.trim().is_empty() { return Err("handler_ref is required".into()); }
        if self.handlers.contains_key(&id) { return Err(format!("duplicate handler registration: {id}")); }
        self.handlers.insert(id, HandlerBinding { handler_ref: reference, handler });
        Ok(())
    }

    pub fn registered_count(&self) -> usize { self.handlers.len() }
    pub fn is_registered(&self, scenario_id: &str) -> bool { self.handlers.contains_key(scenario_id) }

    pub fn execute(&mut self, request: &ExecutionRequest) -> Result<ExecutionReceipt, String> {
        if request.occurrence_id.trim().is_empty() { return Err("occurrence_id is required".into()); }
        if request.attempt == 0 { return Err("attempt must be positive".into()); }
        if request.executor_id.trim().is_empty() || request.environment_id.trim().is_empty() {
            return Err("executor_id and environment_id are required".into());
        }
        validate_commit(&request.source_commit)?;
        if !self.used_occurrences.insert(request.occurrence_id.clone()) {
            return Err("duplicate occurrence_id; retries require a new linked occurrence".into());
        }
        let parsed = match ScenarioId::parse(&request.scenario_id) {
            Ok(id) => id,
            Err(_) => return Ok(self.receipt(request, None, HandlerResult {
                disposition: ExecutionDisposition::Quarantined,
                summary: "Unknown identifier: retain as UNCLASSIFIED; investigate before classification or promotion.".into(),
                recovery: RecoveryAction::ManualReconciliation,
            })),
        };
        if request.source_commit != self.expected_commit {
            return Ok(self.receipt(request, None, HandlerResult {
                disposition: ExecutionDisposition::Blocked,
                summary: "Stale source revision; revalidate against the exact current commit.".into(),
                recovery: RecoveryAction::ManualReconciliation,
            }));
        }
        if !request.preconditions_satisfied || !request.authorization_granted || request.evidence_refs.is_empty()
            || request.evidence_refs.iter().any(|reference| reference.trim().is_empty()) {
            return Ok(self.receipt(request, None, HandlerResult {
                disposition: ExecutionDisposition::Blocked,
                summary: "Precondition, authorization, or evidence gate is unsatisfied; handler was not invoked.".into(),
                recovery: RecoveryAction::Escalate,
            }));
        }
        let binding = match self.handlers.get(&parsed.value) {
            Some(binding) => binding,
            None => return Ok(self.receipt(request, None, HandlerResult {
                disposition: ExecutionDisposition::Blocked,
                summary: "No event-specific handler is registered; no generic success fallback is permitted.".into(),
                recovery: RecoveryAction::Escalate,
            })),
        };
        let handler_ref = binding.handler_ref.clone();
        let result = match binding.handler.execute(request) {
            Ok(result) => result,
            Err(error) => HandlerResult {
                disposition: ExecutionDisposition::HandlerFailed,
                summary: format!("Handler failure: {error}"),
                recovery: RecoveryAction::Escalate,
            },
        };
        Ok(self.receipt(request, Some(handler_ref), result))
    }

    pub fn recover(&mut self, request: &RecoveryRequest) -> Result<RecoveryAction, String> {
        ScenarioId::parse(&request.scenario_id)?;
        if request.source_commit != self.expected_commit { return Err("recovery request is bound to a stale source commit".into()); }
        if request.original_occurrence_id.trim().is_empty() || request.recovery_occurrence_id.trim().is_empty() {
            return Err("original and recovery occurrence IDs are required".into());
        }
        if request.original_occurrence_id == request.recovery_occurrence_id {
            return Err("recovery must preserve the original occurrence and use a distinct recovery occurrence".into());
        }
        if !request.linked_to_original { return Err("recovery occurrence must link to the original occurrence".into()); }
        if request.attempt == 0 || request.original_attempt == 0 {
            return Err("original and recovery attempt numbers must be positive".into());
        }
        if !request.operation_idempotent && request.attempt < 2 {
            return Err("non-idempotent recovery requires a new linked attempt".into());
        }
        if request.executor_id.trim().is_empty() || request.evidence_refs.is_empty() {
            return Err("recovery executor identity and evidence references are required".into());
        }
        if request.operation_idempotent {
            if request.attempt != request.original_attempt {
                return Err("idempotent same-attempt retry must retain the original attempt number".into());
            }
        } else if request.attempt <= request.original_attempt {
            return Err("non-idempotent recovery must use a strictly newer linked attempt".into());
        }
        if !self.used_occurrences.insert(request.recovery_occurrence_id.clone()) {
            return Err("duplicate recovery occurrence_id; recovery records are append-only".into());
        }
        let binding = self.handlers.get(&request.scenario_id)
            .ok_or_else(|| "no registered handler is available to recover this scenario".to_string())?;
        let action = binding.handler.recover(request)?;
        if action == RecoveryAction::RetrySameAttempt && !request.operation_idempotent {
            return Err("handler requested unsafe retry for a non-idempotent operation".into());
        }
        if action == RecoveryAction::CreateLinkedAttempt && request.attempt <= request.original_attempt {
            return Err("handler requested a new attempt without advancing the attempt number".into());
        }
        Ok(action)
    }

    fn receipt(&self, request: &ExecutionRequest, handler_ref: Option<String>, result: HandlerResult) -> ExecutionReceipt {
        ExecutionReceipt {
            scenario_id: request.scenario_id.clone(), occurrence_id: request.occurrence_id.clone(),
            source_commit: request.source_commit.clone(), handler_ref, executor_id: request.executor_id.clone(),
            environment_id: request.environment_id.clone(), attempt: request.attempt,
            evidence_refs: request.evidence_refs.clone(), disposition: result.disposition,
            recovery: result.recovery, summary: result.summary, promotion: "NOT_AUTHORIZED",
        }
    }
}

fn validate_commit(commit: &str) -> Result<(), String> {
    if commit.len() != 40 || !commit.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("source commit must be a full 40-character hexadecimal SHA".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    struct SafeHandler;
    impl ScenarioHandler for SafeHandler {
        fn execute(&self, request: &ExecutionRequest) -> Result<HandlerResult, String> {
            Ok(HandlerResult {
                disposition: ExecutionDisposition::Handled,
                summary: format!("handled {} attempt {}", request.scenario_id, request.attempt),
                recovery: RecoveryAction::None,
            })
        }
        fn recover(&self, request: &RecoveryRequest) -> Result<RecoveryAction, String> {
            if request.operation_idempotent { Ok(RecoveryAction::RetrySameAttempt) }
            else { Ok(RecoveryAction::CreateLinkedAttempt) }
        }
    }

    fn request(id: &str) -> ExecutionRequest {
        ExecutionRequest {
            scenario_id: id.into(), occurrence_id: format!("occ-{id}"),
            source_commit: "a".repeat(40), executor_id: "worker-a".into(),
            environment_id: "sandbox-a".into(), attempt: 1,
            evidence_refs: vec!["artifact:sha256:fixture".into()],
            preconditions_satisfied: true, authorization_granted: true, operation_idempotent: true,
        }
    }

    #[test]
    fn canonical_ids_cover_exact_160_and_matrix_ids_cover_exact_140() {
        for n in 1..=160 { assert_eq!(ScenarioId::parse(&format!("E{n:03}")).unwrap().family, ScenarioFamilyKey::Canonical160); }
        let mut matrix = Vec::new();
        for c in b'A'..=b'L' { for n in 1..=10 { matrix.push(format!("{}{n:02}", c as char)); } }
        for n in 1..=20 { matrix.push(format!("X{n:02}")); }
        assert_eq!(matrix.len(), MATRIX_SCENARIO_COUNT);
        for id in matrix { assert_eq!(ScenarioId::parse(&id).unwrap().family, ScenarioFamilyKey::Matrix140); }
        assert_eq!(TOTAL_SCENARIO_COUNT, 300);
    }

    #[test]
    fn rejects_out_of_range_and_malformed_identifiers() {
        for id in ["E000", "E161", "E1", "A00", "A11", "M01", "X00", "X21", "../E001"] {
            assert!(ScenarioId::parse(id).is_err(), "accepted {id}");
        }
    }

    #[test]
    fn only_registered_handler_runs_and_receipt_never_promotes() {
        let handler = SafeHandler;
        let mut engine = UniversalEventualityExecutionEngine::new("a".repeat(40)).unwrap();
        engine.register("A01", "handler:intake/missing-input:v1", &handler).unwrap();
        let receipt = engine.execute(&request("A01")).unwrap();
        assert_eq!(receipt.disposition, ExecutionDisposition::Handled);
        assert_eq!(receipt.promotion, "NOT_AUTHORIZED");
        assert_eq!(receipt.handler_ref.as_deref(), Some("handler:intake/missing-input:v1"));
        let missing = engine.execute(&request("A02")).unwrap();
        assert_eq!(missing.disposition, ExecutionDisposition::Blocked);
        assert_eq!(missing.recovery, RecoveryAction::Escalate);
    }

    #[test]
    fn missing_evidence_authorization_or_preconditions_block_before_handler() {
        let handler = SafeHandler;
        let mut engine = UniversalEventualityExecutionEngine::new("a".repeat(40)).unwrap();
        engine.register("E001", "handler:cnf-valid:v1", &handler).unwrap();
        let mut r = request("E001"); r.evidence_refs.clear();
        assert_eq!(engine.execute(&r).unwrap().disposition, ExecutionDisposition::Blocked);
        let mut r = request("E001"); r.authorization_granted = false; r.occurrence_id = "occ-no-auth".into();
        assert_eq!(engine.execute(&r).unwrap().disposition, ExecutionDisposition::Blocked);
        let mut r = request("E001"); r.preconditions_satisfied = false; r.occurrence_id = "occ-no-precondition".into();
        assert_eq!(engine.execute(&r).unwrap().disposition, ExecutionDisposition::Blocked);
    }

    #[test]
    fn stale_revision_and_unknown_event_fail_closed() {
        let handler = SafeHandler;
        let mut engine = UniversalEventualityExecutionEngine::new("a".repeat(40)).unwrap();
        engine.register("E001", "handler:cnf-valid:v1", &handler).unwrap();
        let mut stale = request("E001"); stale.source_commit = "b".repeat(40);
        assert_eq!(engine.execute(&stale).unwrap().disposition, ExecutionDisposition::Blocked);
        let unknown = engine.execute(&request("E999")).unwrap();
        assert_eq!(unknown.disposition, ExecutionDisposition::Quarantined);
    }

    #[test]
    fn duplicate_occurrence_is_rejected_and_recovery_must_link_new_attempt() {
        let handler = SafeHandler;
        let mut engine = UniversalEventualityExecutionEngine::new("a".repeat(40)).unwrap();
        engine.register("I01", "handler:recovery:bounded:v1", &handler).unwrap();
        let r = request("I01");
        engine.execute(&r).unwrap();
        assert!(engine.execute(&r).is_err());
        let bad = RecoveryRequest { scenario_id:"I01".into(), original_occurrence_id:"occ-I01".into(),
            recovery_occurrence_id:"occ-I01".into(), source_commit:"a".repeat(40), executor_id:"worker-a".into(),
            attempt:1, original_attempt:1, operation_idempotent:false, linked_to_original:true, evidence_refs:vec!["artifact:recovery".into()] };
        assert!(engine.recover(&bad).is_err());
        let good = RecoveryRequest { recovery_occurrence_id:"occ-I01-retry-2".into(), attempt:2, ..bad };
        assert_eq!(engine.recover(&good).unwrap(), RecoveryAction::CreateLinkedAttempt);
        assert!(engine.recover(&good).is_err());
    }

    #[test]
    fn independent_review_is_distinct_and_never_self_accepts() {
        let review = IndependentReviewEvidence { scenario_id:"E001".into(), source_commit:"a".repeat(40),
            execution_id:"run-1".into(), executor_id:"agent-a".into(), execution_environment:"env-a".into(),
            reviewer_id:"reviewer-b".into(), review_environment:"env-b".into(), review_method:"clean-room-replay".into(),
            artifact_refs:vec!["artifact:replay:1".into()], result_passed:true };
        assert!(review.eligible_for_governance(&"a".repeat(40)).unwrap());
        let mut colluding = review.clone(); colluding.reviewer_id = "agent-a".into();
        assert!(colluding.validate(&"a".repeat(40)).is_err());
        let mut shared_env = review.clone(); shared_env.review_environment = "env-a".into();
        assert!(shared_env.validate(&"a".repeat(40)).is_err());
        let mut failed = review; failed.result_passed = false;
        assert!(failed.validate(&"a".repeat(40)).is_err());
    }
    #[test]
    fn lifecycle_rejects_skipped_and_reverse_transitions() {
        let guards = TransitionGuards {
            authorization_granted: true, exact_head_current: true,
            required_evidence_complete: true, independent_reproduction_passed: true,
            human_approval_granted: true,
        };
        assert!(validate_lifecycle_transition(LifecycleState::Intake, LifecycleState::Executing, guards).is_err());
        assert!(validate_lifecycle_transition(LifecycleState::Merged, LifecycleState::Investigating, guards).is_err());
        assert!(validate_lifecycle_transition(LifecycleState::Accepted, LifecycleState::Executing, guards).is_err());
    }

    #[test]
    fn lifecycle_fails_closed_without_host_authorization() {
        assert!(validate_lifecycle_transition(
            LifecycleState::AuthorizationPending, LifecycleState::Executing,
            TransitionGuards::default(),
        ).unwrap_err().contains("host authorization"));
    }

    #[test]
    fn lifecycle_requires_exact_head_and_complete_evidence_before_review() {
        let authorized = TransitionGuards { authorization_granted: true, ..TransitionGuards::default() };
        assert!(validate_lifecycle_transition(
            LifecycleState::Verifying, LifecycleState::Reproducing, authorized,
        ).unwrap_err().contains("exact current source head"));
        let current_head = TransitionGuards { exact_head_current: true, ..TransitionGuards::default() };
        assert!(validate_lifecycle_transition(
            LifecycleState::Verifying, LifecycleState::Reproducing, current_head,
        ).unwrap_err().contains("mandatory evidence"));
    }

    #[test]
    fn lifecycle_acceptance_requires_independent_reproduction() {
        let evidence = TransitionGuards {
            exact_head_current: true, required_evidence_complete: true,
            ..TransitionGuards::default()
        };
        assert!(validate_lifecycle_transition(
            LifecycleState::EvidenceReview, LifecycleState::Accepted, evidence,
        ).unwrap_err().contains("independent reproduction"));
    }

    #[test]
    fn lifecycle_merge_requires_human_approval_and_current_head() {
        let reproduced = TransitionGuards {
            exact_head_current: true, required_evidence_complete: true,
            independent_reproduction_passed: true, ..TransitionGuards::default()
        };
        assert!(validate_lifecycle_transition(
            LifecycleState::HumanApproval, LifecycleState::Merged, reproduced,
        ).unwrap_err().contains("human approval"));
        let approved = TransitionGuards { human_approval_granted: true, ..reproduced };
        assert!(validate_lifecycle_transition(
            LifecycleState::HumanApproval, LifecycleState::Merged, approved,
        ).is_ok());
    }

    #[test]
    fn lifecycle_allows_only_declared_recovery_routes() {
        let guards = TransitionGuards::default();
        assert!(validate_lifecycle_transition(LifecycleState::Blocked, LifecycleState::Investigating, guards).is_ok());
        assert!(validate_lifecycle_transition(LifecycleState::Rejected, LifecycleState::Revalidation, guards).is_ok());
        assert!(validate_lifecycle_transition(LifecycleState::Merged, LifecycleState::Revalidation, guards).is_err());
    }

}
