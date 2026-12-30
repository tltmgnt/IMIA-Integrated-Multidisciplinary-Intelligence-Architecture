//! Evidence-bound event lifecycle primitives for the IMIA eventuality catalog.
//!
//! The catalog is an identified inventory, not a claim of exhaustive future-event
//! enumeration or proof of implementation coverage. The journal is append-only at
//! the API level; it is not a tamper-proof archive or a replacement for TECT-X,
//! CampaignEvidenceRegistry, or the repository's durable research-event store.
use std::{collections::BTreeSet, fs::{File, OpenOptions}, io::{BufRead, BufReader, Write}, path::{Path, PathBuf}};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LifecycleState {
    Created, InputValidated, Executing, OutcomeCaptured, IndependentlyVerified,
    IndependentlyReproduced, Governed, ClosedAccepted, ClosedRejected,
    ClosedInconclusive, Superseded, Archived, Invalid, Error, Timeout, Cancelled,
    Interrupted, ResourceLimit, Unverified, Quarantined, Disputed, Blocked,
    RecoveryRequired, Inconclusive, FurtherTesting,
}
impl LifecycleState {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Created => "CREATED", Self::InputValidated => "INPUT_VALIDATED",
            Self::Executing => "EXECUTING", Self::OutcomeCaptured => "OUTCOME_CAPTURED",
            Self::IndependentlyVerified => "INDEPENDENTLY_VERIFIED",
            Self::IndependentlyReproduced => "INDEPENDENTLY_REPRODUCED",
            Self::Governed => "GOVERNED", Self::ClosedAccepted => "CLOSED_ACCEPTED",
            Self::ClosedRejected => "CLOSED_REJECTED", Self::ClosedInconclusive => "CLOSED_INCONCLUSIVE",
            Self::Superseded => "SUPERSEDED", Self::Archived => "ARCHIVED",
            Self::Invalid => "INVALID", Self::Error => "ERROR", Self::Timeout => "TIMEOUT",
            Self::Cancelled => "CANCELLED", Self::Interrupted => "INTERRUPTED",
            Self::ResourceLimit => "RESOURCE_LIMIT", Self::Unverified => "UNVERIFIED",
            Self::Quarantined => "QUARANTINED", Self::Disputed => "DISPUTED",
            Self::Blocked => "BLOCKED", Self::RecoveryRequired => "RECOVERY_REQUIRED",
            Self::Inconclusive => "INCONCLUSIVE", Self::FurtherTesting => "FURTHER_TESTING",
        }
    }
    fn parse(value: &str) -> Result<Self, String> {
        const ALL: [LifecycleState; 25] = [
            LifecycleState::Created, LifecycleState::InputValidated, LifecycleState::Executing, LifecycleState::OutcomeCaptured,
            LifecycleState::IndependentlyVerified, LifecycleState::IndependentlyReproduced, LifecycleState::Governed,
            LifecycleState::ClosedAccepted, LifecycleState::ClosedRejected, LifecycleState::ClosedInconclusive,
            LifecycleState::Superseded, LifecycleState::Archived, LifecycleState::Invalid, LifecycleState::Error, LifecycleState::Timeout,
            LifecycleState::Cancelled, LifecycleState::Interrupted, LifecycleState::ResourceLimit, LifecycleState::Unverified,
            LifecycleState::Quarantined, LifecycleState::Disputed, LifecycleState::Blocked, LifecycleState::RecoveryRequired,
            LifecycleState::Inconclusive, LifecycleState::FurtherTesting,
        ];
        ALL.into_iter().find(|state| state.as_str() == value)
            .ok_or_else(|| format!("unknown lifecycle state: {value}"))
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum VerificationStatus { Pending, Verified, Unverified, Failed, NotApplicable }
impl VerificationStatus {
    fn as_str(self) -> &'static str { match self {
        Self::Pending => "PENDING", Self::Verified => "VERIFIED", Self::Unverified => "UNVERIFIED",
        Self::Failed => "FAILED", Self::NotApplicable => "NOT_APPLICABLE",
    }}
    fn parse(s: &str) -> Result<Self, String> { match s {
        "PENDING" => Ok(Self::Pending), "VERIFIED" => Ok(Self::Verified),
        "UNVERIFIED" => Ok(Self::Unverified), "FAILED" => Ok(Self::Failed),
        "NOT_APPLICABLE" => Ok(Self::NotApplicable), _ => Err(format!("unknown verification status: {s}")),
    }}
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Severity { Critical, High, Medium, Low }
impl Severity {
    fn as_str(self) -> &'static str { match self {
        Self::Critical => "CRITICAL", Self::High => "HIGH", Self::Medium => "MEDIUM", Self::Low => "LOW",
    }}
    fn parse(s: &str) -> Result<Self, String> { match s {
        "CRITICAL" => Ok(Self::Critical), "HIGH" => Ok(Self::High),
        "MEDIUM" => Ok(Self::Medium), "LOW" => Ok(Self::Low), _ => Err(format!("unknown severity: {s}")),
    }}
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum GovernanceDecision { Pending, Accept, Reject, Quarantine, Defer, NotRequired }
impl GovernanceDecision {
    fn as_str(self) -> &'static str { match self {
        Self::Pending => "PENDING", Self::Accept => "ACCEPT", Self::Reject => "REJECT",
        Self::Quarantine => "QUARANTINE", Self::Defer => "DEFER", Self::NotRequired => "NOT_REQUIRED",
    }}
    fn parse(s: &str) -> Result<Self, String> { match s {
        "PENDING" => Ok(Self::Pending), "ACCEPT" => Ok(Self::Accept), "REJECT" => Ok(Self::Reject),
        "QUARANTINE" => Ok(Self::Quarantine), "DEFER" => Ok(Self::Defer),
        "NOT_REQUIRED" => Ok(Self::NotRequired), _ => Err(format!("unknown governance decision: {s}")),
    }}
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EventRecord {
    pub record_id: String,
    pub event_id: String,
    pub event_type: String,
    pub experiment_id: Option<String>,
    pub claim_id: Option<String>,
    pub occurred_at: String,
    pub source_component: String,
    pub input_digest: Option<String>,
    pub artifact_digests: Vec<String>,
    pub previous_state: Option<LifecycleState>,
    pub proposed_state: LifecycleState,
    pub evidence_refs: Vec<String>,
    pub verification_status: VerificationStatus,
    pub severity: Severity,
    pub recovery_action: String,
    pub governance_decision: GovernanceDecision,
    pub commit_sha: Option<String>,
    pub curriculum_reference: Option<String>,
    pub supersedes: Option<String>,
}
impl EventRecord {
    pub fn validate(&self) -> Result<(), String> {
        for (name, value) in [("record_id", &self.record_id), ("event_type", &self.event_type),
            ("occurred_at", &self.occurred_at), ("source_component", &self.source_component),
            ("recovery_action", &self.recovery_action)] {
            if value.trim().is_empty() { return Err(format!("{name} is required")); }
        }
        let catalog_id_valid = self.event_id.strip_prefix('E')
            .and_then(|n| n.parse::<u16>().ok()).map(|n| (1..=160).contains(&n)).unwrap_or(false);
        if !(self.event_id == "UNCLASSIFIED" || catalog_id_valid) {
            return Err("event_id must be one of E001-E160 or UNCLASSIFIED".into());
        }
        if let Some(sha) = &self.commit_sha {
            if sha.len() != 40 || !sha.bytes().all(|b| b.is_ascii_hexdigit()) {
                return Err("commit_sha must be a full 40-character hexadecimal SHA".into());
            }
        }
        if self.artifact_digests.iter().chain(self.evidence_refs.iter()).any(|value| value.contains(',')) {
            return Err("artifact digests and evidence references must not contain commas".into());
        }
        if self.artifact_digests.iter().chain(self.evidence_refs.iter()).any(|value| value.contains(',')) {
            return Err("artifact digests and evidence references must not contain commas".into());
        }
        for digest in self.input_digest.iter().chain(self.artifact_digests.iter()) {
            if digest.len() != 64 || !digest.bytes().all(|b| b.is_ascii_hexdigit()) {
                return Err("input and artifact digests must be 64-character hexadecimal SHA-256 values".into());
            }
        }
        if self.proposed_state == LifecycleState::IndependentlyVerified
            && (self.verification_status != VerificationStatus::Verified
                || self.input_digest.is_none() || self.evidence_refs.is_empty()) {
            return Err("independent verification requires VERIFIED status, exact input digest, and evidence references".into());
        }
        if self.proposed_state == LifecycleState::IndependentlyReproduced
            && !self.evidence_refs.iter().any(|r| r.starts_with("campaign-evidence:")) {
            return Err("independent reproduction must reference the existing CampaignEvidenceRegistry".into());
        }
        if self.proposed_state == LifecycleState::ClosedAccepted
            && (self.governance_decision != GovernanceDecision::Accept
                || self.verification_status != VerificationStatus::Verified) {
            return Err("accepted closure requires explicit ACCEPT governance and verified evidence".into());
        }
        if self.event_id == "UNCLASSIFIED" && matches!(self.proposed_state,
            LifecycleState::IndependentlyVerified | LifecycleState::IndependentlyReproduced
            | LifecycleState::Governed | LifecycleState::ClosedAccepted) {
            return Err("unclassified events must be quarantined/investigated before any evidence promotion".into());
        }
        Ok(())
    }
}

pub fn transition_allowed(from: LifecycleState, to: LifecycleState) -> bool {
    use LifecycleState::*;
    matches!((from, to),
        (Created, InputValidated | Invalid | Cancelled | Blocked) |
        (InputValidated, Executing | Invalid | Cancelled | Blocked) |
        (Executing, OutcomeCaptured | Error | Timeout | Cancelled | Interrupted | ResourceLimit | RecoveryRequired) |
        (OutcomeCaptured, IndependentlyVerified | Unverified | Quarantined | Inconclusive | Blocked) |
        (IndependentlyVerified, IndependentlyReproduced | Governed | Disputed | FurtherTesting) |
        (IndependentlyReproduced, Governed | Disputed | FurtherTesting) |
        (Governed, ClosedAccepted | ClosedRejected | ClosedInconclusive | Superseded | Archived) |
        (Error | Timeout | Cancelled | Interrupted | ResourceLimit | Invalid | Unverified | Quarantined | Disputed | Blocked | RecoveryRequired | Inconclusive | FurtherTesting,
            RecoveryRequired | FurtherTesting | ClosedRejected | ClosedInconclusive | Superseded | Archived)
    )
}
pub fn validate_transition(from: LifecycleState, to: LifecycleState, record: &EventRecord) -> Result<(), String> {
    if record.previous_state != Some(from) || record.proposed_state != to {
        return Err("event record does not match requested from/to states".into());
    }
    if !transition_allowed(from, to) { return Err(format!("illegal lifecycle transition {} -> {}", from.as_str(), to.as_str())); }
    record.validate()
}

/// Append-only, versioned line journal. A malformed/truncated line blocks reads and
/// future appends; recovery must append a linked record to a new journal rather than
/// rewriting the original. This provides durability, not cryptographic tamper evidence.
pub struct EventJournal { path: PathBuf }
struct JournalLock(PathBuf);
impl Drop for JournalLock {
    fn drop(&mut self) { let _ = std::fs::remove_file(&self.0); }
}
impl EventJournal {
    pub fn new(path: impl AsRef<Path>) -> Self { Self { path: path.as_ref().to_path_buf() } }
    /// Append a component-local GTP event without claiming canonical E001-E160 classification.
    /// The local scope ID is retained in event_type and canonical event_id remains UNCLASSIFIED.
    pub fn append_gtp_scoped(&self, event_scope_id: &str, mut record: EventRecord) -> Result<usize, String> {
        let suffix = event_scope_id.strip_prefix("GTP-01-").unwrap_or("");
        if suffix.len() != 3 || !suffix.bytes().all(|byte| byte.is_ascii_digit())
            || suffix == "000" || suffix > "023" {
            return Err("GTP event scope ID must be GTP-01-001 through GTP-01-023".into());
        }
        if record.event_type.trim().is_empty() || record.event_type.contains(':') {
            return Err("GTP event type must be non-empty and must not contain ':'".into());
        }
        record.event_id = "UNCLASSIFIED".into();
        record.event_type = format!("{event_scope_id}:{}", record.event_type);
        self.append(&record)
    }

    pub fn append(&self, record: &EventRecord) -> Result<usize, String> {
        self.append_batch(std::slice::from_ref(record))
    }

    /// Validate and append a contiguous lifecycle batch under one journal lock.
    ///
    /// This reduces the interruption window for multi-record transitions and
    /// prevents another writer from interleaving records. It is not a
    /// filesystem transaction: a storage failure during write_all may still
    /// leave a truncated final append, which read_all will reject.
    pub fn append_batch(&self, batch: &[EventRecord]) -> Result<usize, String> {
        if batch.is_empty() {
            return Err("event journal batch must not be empty".into());
        }
        for record in batch {
            record.validate()?;
        }
        let lock_path = self.path.with_extension("lock");
        let _lock_file = OpenOptions::new().write(true).create_new(true).open(&lock_path)
            .map_err(|e| format!("event journal is locked or lock acquisition failed: {e}"))?;
        let _lock = JournalLock(lock_path);
        let prior = self.read_all()?;
        let first_sequence = prior.len();
        let mut previous_state = prior.last().map(|r| r.proposed_state);
        let mut known_ids: BTreeSet<String> = prior.iter().map(|r| r.record_id.clone()).collect();
        let mut encoded = String::new();
        for (offset, record) in batch.iter().enumerate() {
            if !known_ids.insert(record.record_id.clone()) {
                return Err("duplicate record_id; event history is append-only".into());
            }
            match previous_state {
                None => {
                    if record.previous_state.is_some() || record.proposed_state != LifecycleState::Created {
                        return Err("event journal must begin with a CREATED record and no previous state".into());
                    }
                }
                Some(previous) => {
                    if record.previous_state != Some(previous)
                        || !transition_allowed(previous, record.proposed_state) {
                        return Err(format!("event batch record {} does not continue the journal lifecycle", offset));
                    }
                }
            }
            encoded.push_str(&encode_record(first_sequence + offset, record));
            encoded.push('\n');
            previous_state = Some(record.proposed_state);
        }
        let mut file = OpenOptions::new().create(true).append(true).open(&self.path)
            .map_err(|e| format!("open event journal: {e}"))?;
        file.write_all(encoded.as_bytes()).and_then(|_| file.sync_all())
            .map_err(|e| format!("durably append event batch: {e}"))?;
        Ok(first_sequence)
    }
    pub fn read_all(&self) -> Result<Vec<EventRecord>, String> {
        if !self.path.exists() { return Ok(Vec::new()); }
        let file = File::open(&self.path).map_err(|e| format!("open event journal: {e}"))?;
        let mut records: Vec<EventRecord> = Vec::new();
        for (expected, line) in BufReader::new(file).lines().enumerate() {
            let line = line.map_err(|e| format!("read event journal: {e}"))?;
            let (sequence, record) = decode_record(&line)?;
            if sequence != expected { return Err(format!("event sequence mismatch: expected {expected}, got {sequence}")); }
            record.validate()?;
            if expected == 0 {
                if record.previous_state.is_some() || record.proposed_state != LifecycleState::Created {
                    return Err("event journal must begin with a CREATED record and no previous state".into());
                }
            } else {
                let prior = records.last().expect("nonzero sequence has a prior record");
                if record.previous_state != Some(prior.proposed_state)
                    || !transition_allowed(prior.proposed_state, record.proposed_state) {
                    return Err("event journal contains a discontinuous or illegal state transition".into());
                }
            }
            if records.iter().any(|prior: &EventRecord| prior.record_id == record.record_id) {
                return Err("duplicate record_id in event journal".into());
            }
            records.push(record);
        }
        Ok(records)
    }
}
fn escape(value: &str) -> String {
    let mut out = String::new();
    for byte in value.bytes() {
        if byte.is_ascii_alphanumeric() || b"-_.:/".contains(&byte) { out.push(byte as char); }
        else { out.push_str(&format!("%{byte:02X}")); }
    }
    out
}
fn unescape(value: &str) -> Result<String, String> {
    let bytes = value.as_bytes(); let mut out = Vec::new(); let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' {
            if i + 2 >= bytes.len() { return Err("truncated percent escape in event journal".into()); }
            let hex = std::str::from_utf8(&bytes[i+1..i+3]).map_err(|e| e.to_string())?;
            out.push(u8::from_str_radix(hex, 16).map_err(|e| format!("invalid percent escape: {e}"))?); i += 3;
        } else { out.push(bytes[i]); i += 1; }
    }
    String::from_utf8(out).map_err(|e| format!("event journal field is not UTF-8: {e}"))
}
fn encode_record(sequence: usize, r: &EventRecord) -> String {
    let fields = vec![
        "IMIA_EVENT_V1".to_owned(), sequence.to_string(), r.record_id.clone(), r.event_id.clone(),
        r.event_type.clone(), r.experiment_id.as_deref().unwrap_or("").to_owned(), r.claim_id.as_deref().unwrap_or("").to_owned(),
        r.occurred_at.clone(), r.source_component.clone(), r.input_digest.as_deref().unwrap_or("").to_owned(),
        r.artifact_digests.join(","), r.previous_state.map(LifecycleState::as_str).unwrap_or("NONE").to_owned(),
        r.proposed_state.as_str().to_owned(), r.evidence_refs.join(","), r.verification_status.as_str().to_owned(),
        r.severity.as_str().to_owned(), r.recovery_action.clone(), r.governance_decision.as_str().to_owned(),
        r.commit_sha.as_deref().unwrap_or("").to_owned(), r.curriculum_reference.as_deref().unwrap_or("").to_owned(), r.supersedes.as_deref().unwrap_or("").to_owned(),
    ];
    fields.iter().map(|f| escape(f)).collect::<Vec<_>>().join("\t")
}
fn decode_record(line: &str) -> Result<(usize, EventRecord), String> {
    let fields = line.split('\t').map(unescape).collect::<Result<Vec<_>, _>>()?;
    if fields.len() != 21 || fields[0] != "IMIA_EVENT_V1" { return Err("invalid event journal record/version".into()); }
    let sequence = fields[1].parse::<usize>().map_err(|e| format!("invalid event sequence: {e}"))?;
    let opt = |s: &str| if s.is_empty() { None } else { Some(s.to_owned()) };
    let list = |s: &str| if s.is_empty() { Vec::new() } else { s.split(',').map(str::to_owned).collect() };
    let previous_state = if fields[11] == "NONE" { None } else { Some(LifecycleState::parse(&fields[11])?) };
    let record = EventRecord {
        record_id: fields[2].clone(), event_id: fields[3].clone(), event_type: fields[4].clone(),
        experiment_id: opt(&fields[5]), claim_id: opt(&fields[6]), occurred_at: fields[7].clone(),
        source_component: fields[8].clone(), input_digest: opt(&fields[9]), artifact_digests: list(&fields[10]),
        previous_state, proposed_state: LifecycleState::parse(&fields[12])?,
        evidence_refs: list(&fields[13]), verification_status: VerificationStatus::parse(&fields[14])?,
        severity: Severity::parse(&fields[15])?, recovery_action: fields[16].clone(),
        governance_decision: GovernanceDecision::parse(&fields[17])?, commit_sha: opt(&fields[18]),
        curriculum_reference: opt(&fields[19]), supersedes: opt(&fields[20]),
    };
    Ok((sequence, record))
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CoverageStatus { NotImplemented, NotTested, Pass, Fail, Blocked, NotApplicable }
#[derive(Clone, Debug)]
pub struct EventCoverage {
    pub event_id: String,
    pub applicable: bool,
    pub detection: CoverageStatus,
    pub classification: CoverageStatus,
    pub handling: CoverageStatus,
    pub evidence: CoverageStatus,
    pub recovery: CoverageStatus,
    pub governance: CoverageStatus,
    pub exclusion_reason: Option<String>,
    pub implementation_ref: Option<String>,
    pub test_ref: Option<String>,
    pub tested_commit: Option<String>,
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CoverageReport {
    pub detection: (usize, usize), pub classification: (usize, usize),
    pub handling: (usize, usize), pub evidence: (usize, usize),
    pub recovery: (usize, usize), pub governance: (usize, usize),
}
impl CoverageReport {
    /// Product of the four required core dimensions; None means no applicable events.
    pub fn aggregate_product(&self) -> Option<f64> {
        let fractions = [self.detection, self.classification, self.handling, self.recovery];
        if fractions.iter().any(|(_, denominator)| *denominator == 0) { return None; }
        Some(fractions.iter().map(|(numerator, denominator)| *numerator as f64 / *denominator as f64).product())
    }
}
impl EventCoverage {
    pub fn validate(&self) -> Result<(), String> {
        if self.event_id.trim().is_empty() { return Err("coverage event_id is required".into()); }
        let statuses = [self.detection, self.classification, self.handling, self.evidence, self.recovery, self.governance];
        if !self.applicable {
            if self.exclusion_reason.as_deref().unwrap_or("").trim().is_empty() {
                return Err("NOT_APPLICABLE requires an explicit exclusion reason".into());
            }
            if statuses.iter().any(|status| *status != CoverageStatus::NotApplicable) {
                return Err("excluded events must use NOT_APPLICABLE for every coverage dimension".into());
            }
        } else if statuses.contains(&CoverageStatus::NotApplicable) {
            return Err("applicable events cannot silently exclude an individual coverage dimension".into());
        }
        let has_pass = [self.detection, self.classification, self.handling, self.evidence, self.recovery, self.governance]
            .contains(&CoverageStatus::Pass);
        if self.applicable && has_pass {
            if self.implementation_ref.as_deref().unwrap_or("").trim().is_empty()
                || self.test_ref.as_deref().unwrap_or("").trim().is_empty() {
                return Err("PASS coverage requires implementation and test references".into());
            }
            let sha = self.tested_commit.as_deref().unwrap_or("");
            if sha.len() != 40 || !sha.bytes().all(|b| b.is_ascii_hexdigit()) {
                return Err("PASS coverage requires the exact tested 40-character commit SHA".into());
            }
        }
        Ok(())
    }
}
pub fn coverage_report(items: &[EventCoverage]) -> Result<CoverageReport, String> {
    let mut ids = BTreeSet::new();
    let mut counts = [(0usize, 0usize); 6];
    for item in items {
        item.validate()?;
        if !ids.insert(item.event_id.clone()) { return Err(format!("duplicate coverage event: {}", item.event_id)); }
        if !item.applicable { continue; }
        for (index, status) in [item.detection, item.classification, item.handling, item.evidence, item.recovery, item.governance].into_iter().enumerate() {
            counts[index].1 += 1;
            if status == CoverageStatus::Pass { counts[index].0 += 1; }
        }
    }
    Ok(CoverageReport { detection: counts[0], classification: counts[1], handling: counts[2],
        evidence: counts[3], recovery: counts[4], governance: counts[5] })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn record(state: LifecycleState) -> EventRecord {
        EventRecord { record_id: "rec-1".into(), event_id: "E001".into(), event_type: "input_validated".into(),
            experiment_id: Some("exp-1".into()), claim_id: None, occurred_at: "2026-12-28T00:00:00Z".into(),
            source_component: "assurance-test".into(), input_digest: Some("a".repeat(64)), artifact_digests: vec![],
            previous_state: if state == LifecycleState::Created { None } else { Some(LifecycleState::Created) },
            proposed_state: state, evidence_refs: vec!["artifact:sha256:abc".into()],
            verification_status: VerificationStatus::Pending, severity: Severity::Medium, recovery_action: "retry-with-new-attempt".into(),
            governance_decision: GovernanceDecision::Pending, commit_sha: Some("b".repeat(40)),
            curriculum_reference: Some("PR-983".into()), supersedes: None }
    }
    #[test] fn gtp_scoped_append_preserves_local_id_and_unclassified_canonical_id() {
        let path = std::env::temp_dir().join(format!("imia-gtp-event-{}.log", std::process::id()));
        let _ = std::fs::remove_file(&path);
        let journal = EventJournal::new(&path);
        assert_eq!(journal.append_gtp_scoped("GTP-01-004", record(LifecycleState::Created)).unwrap(), 0);
        let stored = journal.read_all().unwrap();
        assert_eq!(stored[0].event_id, "UNCLASSIFIED");
        assert_eq!(stored[0].event_type, "GTP-01-004:input_validated");
        let _ = std::fs::remove_file(path);
    }
    #[test] fn gtp_scoped_append_rejects_unknown_local_ids() {
        let path = std::env::temp_dir().join(format!("imia-gtp-invalid-event-{}.log", std::process::id()));
        let _ = std::fs::remove_file(&path);
        let journal = EventJournal::new(&path);
        assert!(journal.append_gtp_scoped("GTP-01-024", record(LifecycleState::Created)).unwrap_err().contains("scope ID"));
        assert!(journal.append_gtp_scoped("GTP-01-001", record(LifecycleState::Created)).is_ok());
        let _ = std::fs::remove_file(path);
    }
    #[test] fn rejects_illegal_lifecycle_transition() {
        let r = record(LifecycleState::ClosedAccepted);
        assert!(validate_transition(LifecycleState::Created, LifecycleState::ClosedAccepted, &r).is_err());
    }
    #[test] fn verified_state_requires_exact_input_and_evidence() {
        let mut r = record(LifecycleState::IndependentlyVerified);
        r.verification_status = VerificationStatus::Pending;
        assert!(r.validate().is_err());
        r.verification_status = VerificationStatus::Verified;
        r.evidence_refs.clear();
        assert!(r.validate().is_err());
    }
    #[test] fn reproduced_state_must_reference_authoritative_campaign_registry() {
        let mut r = record(LifecycleState::IndependentlyReproduced);
        r.evidence_refs = vec!["replay:123".into()];
        assert!(r.validate().is_err());
        r.evidence_refs.push("campaign-evidence:run-123".into());
        assert!(r.validate().is_ok());
    }
    #[test] fn unclassified_event_cannot_be_promoted() {
        let mut r = record(LifecycleState::IndependentlyVerified);
        r.event_id = "UNCLASSIFIED".into();
        r.verification_status = VerificationStatus::Verified;
        assert!(r.validate().is_err());
    }
    #[test] fn journal_is_append_only_and_survives_reopen() {
        let path = std::env::temp_dir().join(format!("imia-event-journal-{}.log", std::process::id()));
        let _ = std::fs::remove_file(&path);
        let journal = EventJournal::new(&path);
        let first = record(LifecycleState::Created);
        assert_eq!(journal.append(&first).unwrap(), 0);
        assert_eq!(EventJournal::new(&path).read_all().unwrap(), vec![first.clone()]);
        assert!(journal.append(&first).is_err());
        let mut second = first.clone();
        second.record_id = "rec-2".into();
        second.previous_state = Some(LifecycleState::Created);
        second.proposed_state = LifecycleState::InputValidated;
        assert_eq!(journal.append(&second).unwrap(), 1);
        assert_eq!(journal.read_all().unwrap().len(), 2);
        let _ = std::fs::remove_file(path);
    }
    #[test] fn concurrent_writer_lock_fails_closed() {
        let path = std::env::temp_dir().join(format!("imia-event-lock-{}.log", std::process::id()));
        let lock = path.with_extension("lock");
        let _ = std::fs::remove_file(&lock);
        std::fs::write(&lock, "held").unwrap();
        let journal = EventJournal::new(&path);
        assert!(journal.append(&record(LifecycleState::Created)).unwrap_err().contains("locked"));
        let _ = std::fs::remove_file(lock);
        let _ = std::fs::remove_file(path);
    }
    #[test] fn truncated_journal_fails_closed() {
        let path = std::env::temp_dir().join(format!("imia-event-truncated-{}.log", std::process::id()));
        std::fs::write(&path, "IMIA_EVENT_V1%09broken\n").unwrap();
        assert!(EventJournal::new(&path).read_all().is_err());
        let _ = std::fs::remove_file(path);
    }
    #[test] fn coverage_counts_only_pass_and_requires_exclusion_reason() {
        let item = EventCoverage { event_id: "E001".into(), applicable: true,
            detection: CoverageStatus::Pass, classification: CoverageStatus::NotTested,
            handling: CoverageStatus::Pass, evidence: CoverageStatus::Blocked,
            recovery: CoverageStatus::Fail, governance: CoverageStatus::Pass, exclusion_reason: None,
            implementation_ref: Some("assurance/src/eventuality.rs".into()),
            test_ref: Some("eventuality::tests::coverage_counts_only_pass_and_requires_exclusion_reason".into()),
            tested_commit: Some("b".repeat(40)) };
        let report = coverage_report(&[item]).unwrap();
        assert_eq!(report.detection, (1, 1));
        assert_eq!(report.classification, (0, 1));
        assert_eq!(report.evidence, (0, 1));
        assert_eq!(report.recovery, (0, 1));
        assert_eq!(report.aggregate_product(), Some(0.0));
        let excluded = EventCoverage { event_id: "E002".into(), applicable: false,
            detection: CoverageStatus::NotApplicable, classification: CoverageStatus::NotApplicable,
            handling: CoverageStatus::NotApplicable, evidence: CoverageStatus::NotApplicable,
            recovery: CoverageStatus::NotApplicable, governance: CoverageStatus::NotApplicable,
            exclusion_reason: Some("event belongs to another component".into()),
            implementation_ref: None, test_ref: None, tested_commit: None };
        assert!(coverage_report(&[excluded]).unwrap().aggregate_product().is_none());
    }
}
