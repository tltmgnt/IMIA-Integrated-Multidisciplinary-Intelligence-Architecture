//! Universal event-to-assurance mapping contracts.
//!
//! This module validates catalog identity and fail-closed dispatch metadata. It does
//! not claim that an event is implemented merely because it exists in the catalog.
use std::collections::{BTreeMap, BTreeSet};

pub const CATALOG_EVENT_COUNT: usize = 160;

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum TgaDimension {
    Structural, Functional, Temporal, Dependency, Constraint,
    Causal, Evidence, Recovery, Governance, Learning,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MappingStatus { Unmapped, PartiallyMapped, Mapped, Verified }

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CoverageStatus { NotImplemented, NotTested, Pass, Fail, Blocked, NotApplicable }

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EventualityBinding {
    pub event_id: String,
    pub mapping_status: MappingStatus,
    pub source_component: Option<String>,
    pub tga_dimensions: BTreeSet<TgaDimension>,
    pub transition_guard_ref: Option<String>,
    pub rust_handler_ref: Option<String>,
    pub lean_invariant_ref: Option<String>,
    pub test_refs: Vec<String>,
    pub recovery_procedure_ref: Option<String>,
    pub evidence_artifact_refs: Vec<String>,
    pub tect_x_decision_ref: Option<String>,
    pub tested_commit: Option<String>,
    pub detection: CoverageStatus,
    pub classification: CoverageStatus,
    pub handling: CoverageStatus,
    pub evidence_persistence: CoverageStatus,
    pub recovery: CoverageStatus,
    pub governance: CoverageStatus,
}

impl EventualityBinding {
    pub fn validate(&self) -> Result<(), String> {
        if !valid_event_id(&self.event_id) { return Err(format!("invalid catalog event ID: {}", self.event_id)); }
        if self.mapping_status == MappingStatus::Verified {
            if self.source_component.as_deref().unwrap_or("").trim().is_empty()
                || self.transition_guard_ref.as_deref().unwrap_or("").trim().is_empty()
                || self.rust_handler_ref.as_deref().unwrap_or("").trim().is_empty()
                || self.test_refs.is_empty()
                || !self.tested_commit.as_deref().map(valid_commit).unwrap_or(false) {
                return Err(format!("VERIFIED mapping {} requires source, guard, handler, tests, and exact tested commit", self.event_id));
            }
            if [self.detection, self.classification, self.handling, self.evidence_persistence, self.recovery, self.governance]
                .iter().any(|status| *status != CoverageStatus::Pass) {
                return Err(format!("VERIFIED mapping {} requires PASS in all six dimensions", self.event_id));
            }
        }
        if self.mapping_status == MappingStatus::Unmapped && self.rust_handler_ref.is_some() {
            return Err(format!("UNMAPPED event {} cannot claim a Rust handler", self.event_id));
        }
        let has_passing_coverage = self.detection == CoverageStatus::Pass
            || self.classification == CoverageStatus::Pass
            || self.handling == CoverageStatus::Pass
            || self.evidence_persistence == CoverageStatus::Pass
            || self.recovery == CoverageStatus::Pass
            || self.governance == CoverageStatus::Pass;
        let missing_pass_evidence = self.test_refs.is_empty()
            || !self.tested_commit.as_deref().map(valid_commit).unwrap_or(false);
        if has_passing_coverage && missing_pass_evidence {
            return Err(format!(
                "PASS coverage for {} requires test refs and exact tested commit",
                self.event_id
            ));
        }
        Ok(())
    }

    pub fn coverage(&self) -> [CoverageStatus; 6] {
        [self.detection, self.classification, self.handling, self.evidence_persistence, self.recovery, self.governance]
    }
}

pub fn valid_event_id(id: &str) -> bool {
    id.strip_prefix('E').and_then(|n| n.parse::<usize>().ok())
        .map(|n| (1..=CATALOG_EVENT_COUNT).contains(&n) && id == format!("E{n:03}"))
        .unwrap_or(false)
}

pub fn valid_commit(sha: &str) -> bool {
    sha.len() == 40 && sha.bytes().all(|b| b.is_ascii_hexdigit())
}

/// Requires the exact, contiguous canonical inventory E001..E160.
pub fn validate_catalog_ids<'a>(ids: impl IntoIterator<Item = &'a str>) -> Result<(), String> {
    let mut seen = BTreeSet::new();
    for id in ids {
        if !valid_event_id(id) { return Err(format!("unknown or malformed event ID: {id}")); }
        if !seen.insert(id.to_owned()) { return Err(format!("duplicate event ID: {id}")); }
    }
    if seen.len() != CATALOG_EVENT_COUNT { return Err(format!("catalog must contain exactly {CATALOG_EVENT_COUNT} unique IDs; found {}", seen.len())); }
    for n in 1..=CATALOG_EVENT_COUNT {
        let expected = format!("E{n:03}");
        if !seen.contains(&expected) { return Err(format!("catalog is missing {expected}")); }
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DispatchDecision { Execute, QuarantineUnknown, BlockUnmapped, BlockUnverified }

/// Fail-closed preflight. A caller may execute only after receiving Execute and
/// must still persist the occurrence through the authoritative event store.
pub fn dispatch_decision(binding: Option<&EventualityBinding>) -> DispatchDecision {
    match binding {
        None => DispatchDecision::QuarantineUnknown,
        Some(b) if b.mapping_status == MappingStatus::Unmapped => DispatchDecision::BlockUnmapped,
        Some(b) if b.mapping_status != MappingStatus::Verified => DispatchDecision::BlockUnverified,
        Some(b) if b.validate().is_err() => DispatchDecision::BlockUnverified,
        Some(_) => DispatchDecision::Execute,
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DimensionCoverage { pub passed: usize, pub applicable: usize }
impl DimensionCoverage {
    pub fn fraction(&self) -> Option<f64> {
        if self.applicable == 0 { None } else { Some(self.passed as f64 / self.applicable as f64) }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct UniversalCoverageReport {
    pub detection: DimensionCoverage,
    pub classification: DimensionCoverage,
    pub handling: DimensionCoverage,
    pub evidence_persistence: DimensionCoverage,
    pub recovery: DimensionCoverage,
    pub governance: DimensionCoverage,
    pub excluded: usize,
}
impl UniversalCoverageReport {
    pub fn conservative_aggregate(&self) -> Option<f64> {
        let parts = [self.detection.fraction()?, self.classification.fraction()?,
            self.handling.fraction()?, self.recovery.fraction()?];
        Some(parts.into_iter().product())
    }
}

pub fn coverage_report(bindings: &[EventualityBinding]) -> Result<UniversalCoverageReport, String> {
    let mut ids = BTreeSet::new();
    let mut counts = [(0usize, 0usize); 6];
    let mut excluded = 0;
    for binding in bindings {
        binding.validate()?;
        if !ids.insert(binding.event_id.clone()) { return Err(format!("duplicate registry binding: {}", binding.event_id)); }
        let statuses = binding.coverage();
        if statuses.iter().all(|s| *s == CoverageStatus::NotApplicable) { excluded += 1; continue; }
        if statuses.contains(&CoverageStatus::NotApplicable) { return Err(format!("partial NOT_APPLICABLE exclusion for {}", binding.event_id)); }
        for (i, status) in statuses.into_iter().enumerate() {
            counts[i].1 += 1;
            if status == CoverageStatus::Pass { counts[i].0 += 1; }
        }
    }
    let d = |i: usize| DimensionCoverage { passed: counts[i].0, applicable: counts[i].1 };
    Ok(UniversalCoverageReport { detection:d(0), classification:d(1), handling:d(2),
        evidence_persistence:d(3), recovery:d(4), governance:d(5), excluded })
}

/// Adapter boundary for future domain handlers. The registry remains metadata;
/// handlers are injected by the owning runtime and cannot self-authorize governance.
pub trait EventHandler {
    fn handle(&self, event_id: &str, occurrence_id: &str, evidence_refs: &[String]) -> Result<String, String>;
}

pub struct HandlerTable<'a> { handlers: BTreeMap<String, &'a dyn EventHandler> }
impl<'a> HandlerTable<'a> {
    pub fn new() -> Self { Self { handlers: BTreeMap::new() } }
    pub fn register(&mut self, event_id: impl Into<String>, handler: &'a dyn EventHandler) -> Result<(), String> {
        let id = event_id.into();
        if !valid_event_id(&id) { return Err(format!("cannot register unknown event ID: {id}")); }
        if self.handlers.contains_key(&id) { return Err(format!("duplicate handler registration: {id}")); }
        self.handlers.insert(id, handler);
        Ok(())
    }
    pub fn contains(&self, event_id: &str) -> bool { self.handlers.contains_key(event_id) }
    pub fn execute(&self, binding: &EventualityBinding, occurrence_id: &str, evidence_refs: &[String]) -> Result<String, String> {
        if dispatch_decision(Some(binding)) != DispatchDecision::Execute {
            return Err(format!("event {} is not authorized for execution", binding.event_id));
        }
        if occurrence_id.trim().is_empty() { return Err("occurrence_id is required".into()); }
        if evidence_refs.is_empty() { return Err("event occurrence must retain at least one evidence reference".into()); }
        let handler = self.handlers.get(&binding.event_id)
            .ok_or_else(|| format!("verified mapping {} has no registered runtime handler", binding.event_id))?;
        handler.handle(&binding.event_id, occurrence_id, evidence_refs)
    }
}

impl<'a> Default for HandlerTable<'a> {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn unmapped(id: &str) -> EventualityBinding {
        EventualityBinding { event_id:id.into(), mapping_status:MappingStatus::Unmapped,
            source_component:None, tga_dimensions:BTreeSet::new(), transition_guard_ref:None,
            rust_handler_ref:None, lean_invariant_ref:None, test_refs:vec![], recovery_procedure_ref:None,
            evidence_artifact_refs:vec![], tect_x_decision_ref:None, tested_commit:None,
            detection:CoverageStatus::NotImplemented, classification:CoverageStatus::NotImplemented,
            handling:CoverageStatus::NotImplemented, evidence_persistence:CoverageStatus::NotImplemented,
            recovery:CoverageStatus::NotImplemented, governance:CoverageStatus::NotImplemented }
    }
    #[test] fn canonical_inventory_requires_all_160_ids() {
        let ids=(1..=160).map(|n| format!("E{n:03}")).collect::<Vec<_>>();
        validate_catalog_ids(ids.iter().map(String::as_str)).unwrap();
        assert!(validate_catalog_ids(ids[..159].iter().map(String::as_str)).is_err());
    }
    #[test] fn duplicate_and_unknown_ids_are_rejected() {
        assert!(validate_catalog_ids(["E001","E001"]).is_err());
        assert!(!valid_event_id("E000"));
        assert!(!valid_event_id("E161"));
        assert!(!valid_event_id("E1"));
    }
    #[test] fn unmapped_and_unknown_events_fail_closed() {
        assert_eq!(dispatch_decision(None), DispatchDecision::QuarantineUnknown);
        assert_eq!(dispatch_decision(Some(&unmapped("E001"))), DispatchDecision::BlockUnmapped);
    }
    #[test] fn verified_mapping_requires_commit_bound_tests_and_all_coverage() {
        let mut b=unmapped("E001");
        b.mapping_status=MappingStatus::Verified;
        assert!(b.validate().is_err());
        b.source_component=Some("cnf-parser".into());
        b.transition_guard_ref=Some("guard:input-validated".into());
        b.rust_handler_ref=Some("handler:cnf-valid".into());
        b.test_refs=vec!["test:cnf-valid".into()];
        b.tested_commit=Some("a".repeat(40));
        b.detection=CoverageStatus::Pass; b.classification=CoverageStatus::Pass;
        b.handling=CoverageStatus::Pass; b.evidence_persistence=CoverageStatus::Pass;
        b.recovery=CoverageStatus::Pass; b.governance=CoverageStatus::Pass;
        assert!(b.validate().is_ok());
        assert_eq!(dispatch_decision(Some(&b)), DispatchDecision::Execute);
    }
    #[test] fn coverage_never_counts_unknown_as_pass() {
        let report=coverage_report(&[unmapped("E001")]).unwrap();
        assert_eq!(report.detection, DimensionCoverage{passed:0,applicable:1});
        assert_eq!(report.conservative_aggregate(),Some(0.0));
    }
    struct Echo;
    impl EventHandler for Echo {
        fn handle(&self,id:&str,occ:&str,evidence:&[String])->Result<String,String>{
            Ok(format!("{id}:{occ}:{}",evidence.len()))
        }
    }
    #[test] fn handler_dispatch_requires_verified_mapping_and_evidence() {
        let echo=Echo; let mut table=HandlerTable::new();
        table.register("E001",&echo).unwrap();
        let mut b=unmapped("E001");
        assert!(table.execute(&b,"occ-1",&["evidence:1".into()]).is_err());
        b.mapping_status=MappingStatus::Verified; b.source_component=Some("parser".into());
        b.transition_guard_ref=Some("guard:1".into()); b.rust_handler_ref=Some("handler:1".into());
        b.test_refs=vec!["test:1".into()]; b.tested_commit=Some("a".repeat(40));
        b.detection=CoverageStatus::Pass; b.classification=CoverageStatus::Pass; b.handling=CoverageStatus::Pass;
        b.evidence_persistence=CoverageStatus::Pass; b.recovery=CoverageStatus::Pass; b.governance=CoverageStatus::Pass;
        assert_eq!(table.execute(&b,"occ-1",&["evidence:1".into()]).unwrap(),"E001:occ-1:1");
    }
}
