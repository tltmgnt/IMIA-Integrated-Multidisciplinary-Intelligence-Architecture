//! Commit-bound assurance state machine with cryptographically verified human governance.
pub mod eventuality;
pub mod alr_eventuality;
pub mod unified;
pub mod registry;
pub mod uee_export;
pub mod uee_compat;
pub mod ueee;
use std::{collections::{BTreeMap, BTreeSet}, fs, path::{Path, PathBuf}, process::Command, time::{SystemTime, UNIX_EPOCH}};

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum Gate { RepositoryIdentity, CleanRoomReproduction, LeanFormal, RustValidation, Adversarial, Differential, AxiomAudit, Governance }
impl Gate {
    pub const ALL: [Gate; 8] = [Gate::RepositoryIdentity, Gate::CleanRoomReproduction, Gate::LeanFormal, Gate::RustValidation, Gate::Adversarial, Gate::Differential, Gate::AxiomAudit, Gate::Governance];
    pub const TECHNICAL: [Gate; 7] = [Gate::RepositoryIdentity, Gate::CleanRoomReproduction, Gate::LeanFormal, Gate::RustValidation, Gate::Adversarial, Gate::Differential, Gate::AxiomAudit];
    pub fn id(self) -> &'static str { match self {
        Gate::RepositoryIdentity => "repository_identity", Gate::CleanRoomReproduction => "clean_room_reproduction",
        Gate::LeanFormal => "lean_formal", Gate::RustValidation => "rust_validation",
        Gate::Adversarial => "adversarial", Gate::Differential => "differential",
        Gate::AxiomAudit => "axiom_audit", Gate::Governance => "governance",
    }}
    pub fn weight(self) -> u8 { match self {
        Gate::RepositoryIdentity => 10, Gate::CleanRoomReproduction => 15, Gate::LeanFormal => 15,
        Gate::RustValidation => 10, Gate::Adversarial => 15, Gate::Differential => 10,
        Gate::AxiomAudit => 10, Gate::Governance => 15,
    }}
}
impl std::str::FromStr for Gate {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> { Self::ALL.into_iter().find(|g| g.id() == s).ok_or_else(|| format!("unknown gate: {s}")) }
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Status { Pass, Fail, Blocked, Pending }
#[derive(Clone, Debug)]
pub struct Evidence { pub gate: Gate, pub commit: String, pub agent: String, pub command: String,
    pub exit_code: Option<i32>, pub artifact: String, pub independent: bool, pub status: Status }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Decision { Pending, Blocked, NotPassed, EligibleForGovernance, Certified }

/// Opaque proof that an approval was checked against a trusted, repository-pinned approver key.
#[derive(Debug)]
pub struct GovernanceAuthorization { commit: String, approver_id: String, role: String, approval_path: String }
impl GovernanceAuthorization {
    pub fn approver_id(&self) -> &str { &self.approver_id }
    pub fn role(&self) -> &str { &self.role }
}

#[derive(Clone, Debug)]
pub struct Assessment { pub expected_commit: String, records: BTreeMap<Gate, Evidence> }
impl Assessment {
    pub fn new(commit: impl Into<String>) -> Result<Self, String> {
        let commit = commit.into();
        if commit.len() != 40 || !commit.bytes().all(|b| b.is_ascii_hexdigit()) { return Err("expected a full 40-character Git commit SHA".into()); }
        Ok(Self { expected_commit: commit.to_ascii_lowercase(), records: BTreeMap::new() })
    }
    pub fn record(&mut self, e: Evidence) -> Result<(), String> {
        if e.gate == Gate::Governance { return Err("governance cannot be self-recorded; use verified GovernanceAuthorization".into()); }
        self.record_checked(e)
    }
    fn record_checked(&mut self, e: Evidence) -> Result<(), String> {
        if e.commit.to_ascii_lowercase() != self.expected_commit { return Err(format!("stale evidence for {}: expected {}, got {}", e.gate.id(), self.expected_commit, e.commit)); }
        if e.agent.trim().is_empty() || e.command.trim().is_empty() { return Err("agent and command must be recorded".into()); }
        if self.records.values().any(|prior| prior.agent.eq_ignore_ascii_case(&e.agent)) {
            return Err("each technical gate must have a distinct agent identity".into());
        }
        if e.status == Status::Pass && (e.exit_code != Some(0) || e.artifact.trim().is_empty()) { return Err("PASS requires exit_code=0 and a retained artifact path".into()); }
        self.records.insert(e.gate, e); Ok(())
    }
    pub fn authorize_governance(&mut self, auth: GovernanceAuthorization) -> Result<(), String> {
        if self.records.contains_key(&Gate::Governance) { return Err("governance authorization is immutable once recorded".into()); }
        if auth.commit != self.expected_commit { return Err("governance authorization is bound to a different commit".into()); }
        if !Gate::TECHNICAL.iter().all(|g| self.records.get(g).map(|e| e.status) == Some(Status::Pass)) {
            return Err("human governance authorization cannot be applied before all seven technical gates pass".into());
        }
        let agents: Vec<String> = Gate::TECHNICAL.iter()
            .filter_map(|g| self.records.get(g).map(|e| e.agent.clone())).collect();
        if agents.iter().any(|a| a.eq_ignore_ascii_case(&auth.approver_id)) {
            return Err("governance approver must be independent of technical evidence agents".into());
        }
        self.record_checked(Evidence { gate: Gate::Governance, commit: auth.commit, agent: auth.approver_id,
            command: format!("Ed25519 approval verified (role: {})", auth.role), exit_code: Some(0),
            artifact: auth.approval_path, independent: true, status: Status::Pass })
    }
    pub fn score(&self) -> u8 {
        self.records.values().filter(|e| e.status == Status::Pass).map(|e| e.gate.weight() as u16).sum::<u16>().min(100) as u8
    }
    pub fn missing(&self) -> Vec<Gate> { Gate::ALL.into_iter().filter(|g| self.records.get(g).map(|e| e.status) != Some(Status::Pass)).collect() }
    pub fn decision(&self) -> Decision {
        if self.records.values().any(|e| e.status == Status::Fail || e.status == Status::Blocked) { return Decision::NotPassed; }
        let technical_complete = Gate::TECHNICAL.iter().all(|g| self.records.get(g).map(|e| e.status) == Some(Status::Pass));
        if !technical_complete { return Decision::Pending; }
        if !self.records.contains_key(&Gate::Governance) { return Decision::EligibleForGovernance; }
        let required = [Gate::CleanRoomReproduction, Gate::Adversarial, Gate::Differential, Gate::Governance];
        let independent = required.iter().all(|g| self.records.get(g).map(|e| e.independent && e.status == Status::Pass).unwrap_or(false));
        let identities: Vec<String> = required.iter().filter_map(|g| self.records.get(g).map(|e| e.agent.clone())).collect();
        if !independent || validate_independence(&identities).is_err() { return Decision::Blocked; }
        Decision::Certified
    }
    pub fn records(&self) -> &BTreeMap<Gate, Evidence> { &self.records }
}

fn parse_kv(path: &Path) -> Result<BTreeMap<String, String>, String> {
    let body = fs::read_to_string(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let mut fields = BTreeMap::new();
    for (n, line) in body.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let (k, v) = line.split_once('=').ok_or_else(|| format!("{}:{}: expected key=value", path.display(), n + 1))?;
        if k.is_empty() || v.is_empty() || fields.insert(k.to_owned(), v.to_owned()).is_some() {
            return Err(format!("{}:{}: empty or duplicate field", path.display(), n + 1));
        }
    }
    Ok(fields)
}
fn hex(bytes: &[u8]) -> String { bytes.iter().map(|b| format!("{b:02x}")).collect() }
fn safe_relative(path: &str) -> Result<PathBuf, String> {
    let p = Path::new(path);
    if p.is_absolute() || p.components().any(|c| !matches!(c, std::path::Component::Normal(_))) {
        return Err("approval signature path must be a safe repository-relative path".into());
    }
    Ok(p.to_path_buf())
}
fn valid_hex(s: &str, n: usize) -> bool { s.len() == n && s.bytes().all(|b| b.is_ascii_hexdigit()) }

/// Verify a signed, commit- and evidence-manifest-bound human approval.
/// Trust is anchored in the merge-base snapshot shared by the target commit and locally fetched protected refs/remotes/origin/main.
pub fn verify_governance_approval(repo: &Path, commit: &str, approval_path: &Path, manifest_path: &Path) -> Result<GovernanceAuthorization, String> {
    let approval_file = if approval_path.is_absolute() { approval_path.to_path_buf() } else { repo.join(approval_path) };
    let canonical_commit = commit.to_ascii_lowercase();
    if canonical_commit.len() != 40 || !canonical_commit.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("expected a full 40-character Git commit SHA".into());
    }
    let fields = parse_kv(&approval_file)?;
    let expected = ["approver_id", "key_id", "role", "commit", "decision", "signed_at_utc", "evidence_sha256", "signature_file"];
    if fields.len() != expected.len() || expected.iter().any(|k| !fields.contains_key(*k)) {
        return Err("approval record must contain exactly the eight documented fields".into());
    }
    let get = |k: &str| fields.get(k).map(String::as_str).unwrap_or("");
    if get("commit").to_ascii_lowercase() != canonical_commit { return Err("approval commit does not match requested exact HEAD".into()); }
    if get("decision") != "approve" { return Err("governance decision must be approve".into()); }
    if get("approver_id").trim().is_empty() || get("role").trim().is_empty() || get("key_id").trim().is_empty() { return Err("approver, role, and key ID are required".into()); }
    if !get("key_id").bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_') { return Err("invalid key_id".into()); }
    let timestamp = get("signed_at_utc").as_bytes();
    if timestamp.len() != 20 || timestamp[4] != b'-' || timestamp[7] != b'-' ||
        timestamp[10] != b'T' || timestamp[13] != b':' || timestamp[16] != b':' ||
        timestamp[19] != b'Z' || timestamp.iter().enumerate().any(|(i, b)| {
            ![4, 7, 10, 13, 16, 19].contains(&i) && !b.is_ascii_digit()
        }) {
        return Err("signed_at_utc must be an RFC3339 UTC timestamp in YYYY-MM-DDTHH:MM:SSZ form".into());
    }
    if !valid_hex(get("evidence_sha256"), 64) { return Err("evidence_sha256 must be 64 hexadecimal characters".into()); }

    // Trust anchors are read from the protected main-branch common ancestor, never from
    // the candidate checkout. This prevents a PR from authorizing its own signing key.
    let base = Command::new("git").arg("-C").arg(repo).arg("merge-base")
        .arg(&canonical_commit).arg("refs/remotes/origin/main")
        .output().map_err(|e| format!("resolve trusted merge base with origin/main: {e}"))?;
    if !base.status.success() { return Err("cannot resolve a common trusted base with origin/main; fetch origin main and rebase the target".into()); }
    let trust_base = String::from_utf8_lossy(&base.stdout).trim().to_owned();
    if !valid_hex(&trust_base, 40) { return Err("trusted merge base did not resolve to a full commit SHA".into()); }
    let registry_output = Command::new("git").arg("-C").arg(repo)
        .arg("show").arg(format!("{trust_base}:assurance/trust/governance-approvers.tsv"))
        .output().map_err(|e| format!("read trusted approver registry from origin/main: {e}"))?;
    if !registry_output.status.success() { return Err("trusted approver registry is absent from origin/main".into()); }
    let registry = String::from_utf8(registry_output.stdout).map_err(|e| format!("trusted registry is not UTF-8: {e}"))?;
    let mut matching_rows = Vec::new();
    for line in registry.lines().map(str::trim).filter(|l| !l.is_empty() && !l.starts_with('#')) {
        let cols: Vec<_> = line.split('\t').collect();
        if cols.len() == 4 && cols[0] == get("key_id") { matching_rows.push(cols); }
    }
    if matching_rows.len() != 1 || matching_rows[0][1] != get("approver_id") ||
        matching_rows[0][2] != get("role") || matching_rows[0][3] != "active" {
        return Err("approver/key/role is not uniquely active in the trusted registry".into());
    }
    let key_output = Command::new("git").arg("-C").arg(repo)
        .arg("show").arg(format!("{trust_base}:assurance/trust/governance-approvers/{}.pem", get("key_id")))
        .output().map_err(|e| format!("read trusted approver key from origin/main: {e}"))?;
    if !key_output.status.success() { return Err("trusted approver public key is absent from origin/main".into()); }
    let nonce = SystemTime::now().duration_since(UNIX_EPOCH).map_err(|e| e.to_string())?.as_nanos();
    let trusted_key = key_output.stdout;

    let manifest = if manifest_path.is_absolute() { manifest_path.to_path_buf() } else { repo.join(manifest_path) };
    let digest = Command::new("openssl").args(["dgst", "-sha256", "-binary"]).arg(&manifest)
        .output().map_err(|e| format!("launch openssl for manifest digest: {e}"))?;
    if !digest.status.success() { return Err("openssl could not hash evidence manifest".into()); }
    if hex(&digest.stdout) != get("evidence_sha256").to_ascii_lowercase() { return Err("evidence manifest SHA-256 does not match signed approval".into()); }

    let signature_rel = safe_relative(get("signature_file"))?;
    let signature = repo.join(signature_rel);
    if !signature.is_file() { return Err("detached governance signature file is missing".into()); }
    let payload = format!("IMIA-OMEGA-GOVERNANCE-APPROVAL-V1\ncommit={}\napprover_id={}\nkey_id={}\nrole={}\ndecision=approve\nsigned_at_utc={}\nevidence_sha256={}\n",
        canonical_commit, get("approver_id"), get("key_id"), get("role"), get("signed_at_utc"), get("evidence_sha256"));
    let key_path = std::env::temp_dir().join(format!("imia-governance-key-{}-{nonce}.pem", std::process::id()));
    fs::write(&key_path, trusted_key).map_err(|e| format!("write trusted public key: {e}"))?;
    let payload_path = std::env::temp_dir().join(format!("imia-governance-{}-{nonce}.payload", std::process::id()));
    fs::write(&payload_path, payload.as_bytes()).map_err(|e| format!("write signed payload: {e}"))?;
    let verified = Command::new("openssl").args(["pkeyutl", "-verify", "-pubin", "-inkey"])
        .arg(&key_path).args(["-rawin", "-in"]).arg(&payload_path).arg("-sigfile").arg(&signature).output()
        .map_err(|e| format!("launch openssl signature verification: {e}"));
    let _ = fs::remove_file(&payload_path);
    let _ = fs::remove_file(&key_path);
    let output = verified?;
    if !output.status.success() { return Err("Ed25519 governance signature verification failed".into()); }
    Ok(GovernanceAuthorization { commit: canonical_commit, approver_id: get("approver_id").into(),
        role: get("role").into(), approval_path: approval_file.display().to_string() })
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Event { HeadChanged, LeanFailure, TestFailure, ParserDisagreement, AuditIncomplete, ArtifactMissing, AgentDisagreement, EnvironmentMismatch, RepairChangesAssumptions, AllGatesPassed, NoSafeRepair }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Response { InvalidateAndRestart, FreezeAndDiagnose, PreserveCounterexample, BlockAndAudit, ReproduceArtifact, IndependentAdjudication, CompareEnvironment, RequireMathematicalReview, OfferGovernanceCertification, StopAndEscalate }
pub fn response_for(event: Event) -> Response { match event {
    Event::HeadChanged => Response::InvalidateAndRestart,
    Event::LeanFailure | Event::TestFailure => Response::FreezeAndDiagnose,
    Event::ParserDisagreement => Response::PreserveCounterexample,
    Event::AuditIncomplete => Response::BlockAndAudit,
    Event::ArtifactMissing => Response::ReproduceArtifact,
    Event::AgentDisagreement => Response::IndependentAdjudication,
    Event::EnvironmentMismatch => Response::CompareEnvironment,
    Event::RepairChangesAssumptions => Response::RequireMathematicalReview,
    Event::AllGatesPassed => Response::OfferGovernanceCertification,
    Event::NoSafeRepair => Response::StopAndEscalate,
}}
pub fn validate_independence(agents: &[String]) -> Result<(), String> {
    let mut seen = BTreeSet::new();
    for a in agents { if a.trim().is_empty() || !seen.insert(a.trim().to_ascii_lowercase()) {
        return Err("independent gates must use distinct, non-empty agent identities".into());
    }}
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    fn sha() -> String { "a".repeat(40) }
    fn ev(gate: Gate, status: Status) -> Evidence { Evidence { gate, commit: sha(), agent: format!("agent-{}", gate.id()), command: "test-command".into(), exit_code: Some(0), artifact: "evidence.log".into(), independent: true, status } }
    fn technical_assessment() -> Assessment { let mut a = Assessment::new(sha()).unwrap(); for g in Gate::TECHNICAL { a.record(ev(g, Status::Pass)).unwrap(); } a }
    #[test] fn rejects_stale_commit() { let mut a = Assessment::new(sha()).unwrap(); let mut e = ev(Gate::LeanFormal, Status::Pass); e.commit = "b".repeat(40); assert!(a.record(e).unwrap_err().contains("stale evidence")); }
    #[test] fn pass_requires_retained_artifact_and_zero_exit() { let mut a = Assessment::new(sha()).unwrap(); let mut e = ev(Gate::LeanFormal, Status::Pass); e.artifact.clear(); assert!(a.record(e).is_err()); }
    #[test] fn governance_cannot_be_self_recorded() { let mut a = Assessment::new(sha()).unwrap(); assert!(a.record(ev(Gate::Governance, Status::Pass)).unwrap_err().contains("cannot be self-recorded")); }
    #[test] fn seven_technical_gates_are_eligible_but_not_certified() { let a = technical_assessment(); assert_eq!(a.score(), 85); assert_eq!(a.decision(), Decision::EligibleForGovernance); assert_eq!(a.missing(), vec![Gate::Governance]); }
    #[test] fn authorization_requires_technical_gates() { let mut a = Assessment::new(sha()).unwrap(); let auth = GovernanceAuthorization { commit: sha(), approver_id: "human".into(), role: "reviewer".into(), approval_path: "approval.tsv".into() }; assert!(a.authorize_governance(auth).unwrap_err().contains("before all seven")); }
    #[test] fn governance_approver_must_be_independent() { let mut a = technical_assessment(); let auth = GovernanceAuthorization { commit: sha(), approver_id: "agent-clean_room_reproduction".into(), role: "reviewer".into(), approval_path: "approval.tsv".into() }; assert!(a.authorize_governance(auth).unwrap_err().contains("independent")); }
    #[test] fn valid_opaque_authorization_completes_assessment() { let mut a = technical_assessment(); let auth = GovernanceAuthorization { commit: sha(), approver_id: "human-reviewer".into(), role: "independent-reviewer".into(), approval_path: "approval.tsv".into() }; a.authorize_governance(auth).unwrap(); assert_eq!(a.score(), 100); assert_eq!(a.decision(), Decision::Certified); }
    #[test] fn duplicate_independent_agents_block_certification() { let mut a = technical_assessment(); let auth = GovernanceAuthorization { commit: sha(), approver_id: "agent-clean_room_reproduction".into(), role: "reviewer".into(), approval_path: "approval.tsv".into() }; assert!(a.authorize_governance(auth).unwrap_err().contains("independent")); }
    #[test] fn independence_rejects_shared_agent_identity() { assert!(validate_independence(&["same".into(), "SAME".into()]).is_err()); }
    #[test] fn eventuality_matrix_is_total_for_declared_events() { for e in [Event::HeadChanged, Event::LeanFailure, Event::TestFailure, Event::ParserDisagreement, Event::AuditIncomplete, Event::ArtifactMissing, Event::AgentDisagreement, Event::EnvironmentMismatch, Event::RepairChangesAssumptions, Event::AllGatesPassed, Event::NoSafeRepair] { let _ = response_for(e); } assert_eq!(response_for(Event::HeadChanged), Response::InvalidateAndRestart); assert_eq!(response_for(Event::AllGatesPassed), Response::OfferGovernanceCertification); }
    fn signed_approval_fixture() -> (PathBuf, PathBuf, PathBuf, String) {
        use std::process::Command;
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let root = std::env::temp_dir().join(format!("imia-gov-test-{}-{nonce}", std::process::id()));
        let trust = root.join("assurance/trust/governance-approvers");
        let signatures = root.join("governance");
        fs::create_dir_all(&trust).unwrap();
        fs::create_dir_all(&signatures).unwrap();
        let private = root.join("approver-private.pem");
        let public = trust.join("test-reviewer.pem");
        assert!(Command::new("openssl").args(["genpkey", "-algorithm", "ED25519", "-out"]).arg(&private).status().unwrap().success());
        assert!(Command::new("openssl").args(["pkey", "-in"]).arg(&private).args(["-pubout", "-out"]).arg(&public).status().unwrap().success());
        fs::write(root.join("assurance/trust/governance-approvers.tsv"),
            "test-reviewer\thuman-reviewer\tindependent-reviewer\tactive\n").unwrap();
        assert!(Command::new("git").arg("-C").arg(&root).args(["init", "-b", "main"]).status().unwrap().success());
        assert!(Command::new("git").arg("-C").arg(&root).args(["config", "user.email", "assurance-test@example.invalid"]).status().unwrap().success());
        assert!(Command::new("git").arg("-C").arg(&root).args(["config", "user.name", "Assurance Test"]).status().unwrap().success());
        assert!(Command::new("git").arg("-C").arg(&root).args(["add", "assurance/trust/governance-approvers.tsv", "assurance/trust/governance-approvers/test-reviewer.pem"]).status().unwrap().success());
        assert!(Command::new("git").arg("-C").arg(&root).args(["commit", "-m", "trusted test key"]).status().unwrap().success());
        let base = Command::new("git").arg("-C").arg(&root).args(["rev-parse", "HEAD"]).output().unwrap();
        assert!(base.status.success());
        let commit = String::from_utf8(base.stdout).unwrap().trim().to_owned();
        assert!(Command::new("git").arg("-C").arg(&root).arg("update-ref").arg("refs/remotes/origin/main").arg(&commit).status().unwrap().success());
        let manifest = root.join("evidence.json");
        fs::write(&manifest, r#"{"commit":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}"#).unwrap();
        let digest = Command::new("openssl").args(["dgst", "-sha256", "-binary"]).arg(&manifest).output().unwrap();
        assert!(digest.status.success());
        let digest_hex = hex(&digest.stdout);
        let timestamp = "2026-12-27T18:30:00Z";
        let payload = format!("IMIA-OMEGA-GOVERNANCE-APPROVAL-V1\ncommit={commit}\napprover_id=human-reviewer\nkey_id=test-reviewer\nrole=independent-reviewer\ndecision=approve\nsigned_at_utc={timestamp}\nevidence_sha256={digest_hex}\n");
        let payload_path = root.join("approval.payload");
        fs::write(&payload_path, payload).unwrap();
        let signature = signatures.join("approval.sig");
        assert!(Command::new("openssl").args(["pkeyutl", "-sign", "-rawin", "-inkey"]).arg(&private)
            .arg("-in").arg(&payload_path).arg("-out").arg(&signature).status().unwrap().success());
        let approval = root.join("approval.tsv");
        fs::write(&approval, format!("approver_id=human-reviewer\nkey_id=test-reviewer\nrole=independent-reviewer\ncommit={commit}\ndecision=approve\nsigned_at_utc={timestamp}\nevidence_sha256={digest_hex}\nsignature_file=governance/approval.sig\n")).unwrap();
        (root, approval, manifest, commit)
    }
    #[test]
    fn verifies_real_ed25519_human_approval_and_manifest_binding() {
        let (root, approval, manifest, commit) = signed_approval_fixture();
        // Candidate working-tree edits cannot add or replace their own trust anchor.
        fs::write(root.join("assurance/trust/governance-approvers.tsv"), "# untrusted candidate change\\n").unwrap();
        fs::remove_file(root.join("assurance/trust/governance-approvers/test-reviewer.pem")).unwrap();
        let auth = verify_governance_approval(&root, &commit, &approval, &manifest).unwrap();
        assert_eq!(auth.approver_id(), "human-reviewer");
        assert_eq!(auth.role(), "independent-reviewer");
        let _ = fs::remove_dir_all(root);
    }
    #[test]
    fn rejects_manifest_tampering_after_human_signature() {
        let (root, approval, manifest, commit) = signed_approval_fixture();
        fs::write(&manifest, "tampered").unwrap();
        let err = verify_governance_approval(&root, &commit, &approval, &manifest).unwrap_err();
        assert!(err.contains("SHA-256"));
        let _ = fs::remove_dir_all(root);
    }

    #[test]
    fn rejects_invalid_ed25519_signature() {
        let (root, approval, manifest, commit) = signed_approval_fixture();
        let signature = root.join("governance/approval.sig");
        let mut bytes = fs::read(&signature).unwrap();
        bytes[0] ^= 0x01;
        fs::write(&signature, bytes).unwrap();
        let err = verify_governance_approval(&root, &commit, &approval, &manifest).unwrap_err();
        assert!(err.contains("signature verification failed"));
        let _ = fs::remove_dir_all(root);
    }

}
