//! IRRL-Ω: Independent Research Review Layer contracts.
//! This crate validates review records; it does not authenticate identities,
//! prove theorems, or authorize TECT-X claim-state transitions.
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;

pub const DOSSIER_SCHEMA: &str = "imia.irrl.dossier.v1";
pub const REVIEW_SCHEMA: &str = "imia.irrl.review-report.v1";

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ContractError {
    EmptyField(&'static str), InvalidSha256, DuplicateArtifact, DuplicateScope,
    DuplicateFinding, MissingConflictDeclaration, ConflictedReviewer,
    ReviewerIsAuthor, DossierRevisionMismatch, InvalidTransition,
    MissingEvidenceReference, InvalidReproductionRecord, InvalidVocabulary,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DossierArtifact {
    pub artifact_id: String, pub media_type: String, pub locator: String,
    pub sha256: String, pub role: String,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ResearchDossier {
    pub schema: String, pub campaign_id: String, pub revision: u64,
    pub source_commit: String, pub authors: Vec<String>,
    pub artifacts: Vec<DossierArtifact>, pub declared_limitations: Vec<String>,
}
impl ResearchDossier {
    pub fn validate(&self) -> Result<(), ContractError> {
        if self.schema != DOSSIER_SCHEMA { return Err(ContractError::EmptyField("schema")); }
        required(&self.campaign_id, "campaign_id")?;
        required(&self.source_commit, "source_commit")?;
        if self.revision == 0 || self.artifacts.is_empty() {
            return Err(ContractError::EmptyField("revision/artifacts"));
        }
        let mut ids = BTreeSet::new();
        for a in &self.artifacts {
            required(&a.artifact_id, "artifact_id")?;
            required(&a.media_type, "media_type")?;
            required(&a.locator, "locator")?;
            required(&a.role, "role")?;
            if !ids.insert(&a.artifact_id) { return Err(ContractError::DuplicateArtifact); }
            validate_sha256(&a.sha256)?;
        }
        Ok(())
    }
    pub fn artifact(&self, id: &str) -> Option<&DossierArtifact> {
        self.artifacts.iter().find(|a| a.artifact_id == id)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConflictDeclaration { NotDeclared, DeclaredNone, DeclaredConflict }
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewerAttestation {
    pub reviewer_id: String, pub expertise: Vec<String>,
    pub identity_assurance: String, pub conflict_declaration: ConflictDeclaration,
    pub conflict_details: Vec<String>,
}
impl ReviewerAttestation {
    pub fn validate_for_assignment(&self, dossier: &ResearchDossier) -> Result<(), ContractError> {
        required(&self.reviewer_id, "reviewer_id")?;
        required(&self.identity_assurance, "identity_assurance")?;
        if self.expertise.is_empty() { return Err(ContractError::EmptyField("expertise")); }
        match self.conflict_declaration {
            ConflictDeclaration::NotDeclared => return Err(ContractError::MissingConflictDeclaration),
            ConflictDeclaration::DeclaredConflict => return Err(ContractError::ConflictedReviewer),
            ConflictDeclaration::DeclaredNone => {}
        }
        if dossier.authors.iter().any(|a| a == &self.reviewer_id) {
            return Err(ContractError::ReviewerIsAuthor);
        }
        Ok(())
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ReviewState {
    Invited, Registered, ConflictChecked, Assigned, EvidenceAccess, InProgress,
    Submitted, IndependentlyAudited, Reproduced, NotReproduced, Inconclusive,
    GovernanceReview, AcceptedAsReview, RevisionRequested,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewLifecycle {
    pub review_id: String, pub reviewer_id: String,
    pub dossier_revision: u64, pub state: ReviewState,
}
impl ReviewLifecycle {
    pub fn transition(&self, next: ReviewState) -> Result<Self, ContractError> {
        use ReviewState::*;
        let allowed = matches!((self.state, next),
            (Invited, Registered) | (Registered, ConflictChecked) |
            (ConflictChecked, Assigned) | (Assigned, EvidenceAccess) |
            (EvidenceAccess, InProgress) | (InProgress, Submitted) |
            (Submitted, IndependentlyAudited) |
            (IndependentlyAudited, Reproduced) |
            (IndependentlyAudited, NotReproduced) |
            (IndependentlyAudited, Inconclusive) |
            (Reproduced, GovernanceReview) | (NotReproduced, GovernanceReview) |
            (Inconclusive, GovernanceReview) |
            (GovernanceReview, AcceptedAsReview) |
            (GovernanceReview, RevisionRequested) |
            (RevisionRequested, EvidenceAccess));
        if !allowed { return Err(ContractError::InvalidTransition); }
        Ok(Self { state: next, ..self.clone() })
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ExecutionReproduction { NotRun, Reproduced, NotReproduced, Inconclusive }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MathematicalAssessment { NotAssessed, ReviewCompleted, ObjectionRaised, Inconclusive }
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReproductionRecord {
    pub build: ExecutionReproduction, pub experiment: ExecutionReproduction,
    pub mathematical_assessment: MathematicalAssessment,
    pub environment_digest: Option<String>, pub input_digest: Option<String>,
    pub output_digest: Option<String>, pub execution_log_artifact_id: Option<String>,
}
impl ReproductionRecord {
    pub fn validate(&self) -> Result<(), ContractError> {
        for d in [&self.environment_digest, &self.input_digest, &self.output_digest].into_iter().flatten() {
            validate_sha256(d)?;
        }
        if (self.build == ExecutionReproduction::Reproduced ||
            self.experiment == ExecutionReproduction::Reproduced) &&
            (self.environment_digest.is_none() || self.input_digest.is_none() ||
             self.output_digest.is_none() || self.execution_log_artifact_id.is_none()) {
            return Err(ContractError::InvalidReproductionRecord);
        }
        // Replaying a build or experiment never changes mathematical_assessment.
        Ok(())
    }
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewFinding {
    pub finding_id: String, pub category: String, pub severity: String,
    pub statement: String, pub evidence_artifact_ids: Vec<String>, pub disposition: String,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewReport {
    pub schema: String, pub report_id: String, pub review_id: String,
    pub reviewer_id: String, pub dossier_revision: u64, pub dossier_digest: String,
    pub scope: Vec<String>, pub findings: Vec<ReviewFinding>,
    pub reproduction: ReproductionRecord, pub conclusion: String, pub limitations: Vec<String>,
}
impl ReviewReport {
    pub fn validate(&self, dossier: &ResearchDossier, lifecycle: &ReviewLifecycle)
        -> Result<(), ContractError> {
        dossier.validate()?;
        if self.schema != REVIEW_SCHEMA { return Err(ContractError::EmptyField("schema")); }
        for (v, n) in [(&self.report_id, "report_id"), (&self.review_id, "review_id"),
            (&self.reviewer_id, "reviewer_id"), (&self.conclusion, "conclusion")] { required(v, n)?; }
        validate_sha256(&self.dossier_digest)?;
        if !["CHALLENGED", "REPRODUCED", "INCONCLUSIVE", "NO_ISSUES_FOUND_WITHIN_SCOPE"]
            .contains(&self.conclusion.as_str()) {
            return Err(ContractError::InvalidVocabulary);
        }
        if self.dossier_revision != dossier.revision || lifecycle.dossier_revision != dossier.revision {
            return Err(ContractError::DossierRevisionMismatch);
        }
        if self.review_id != lifecycle.review_id || self.reviewer_id != lifecycle.reviewer_id {
            return Err(ContractError::EmptyField("review/lifecycle identity mismatch"));
        }
        if !matches!(lifecycle.state, ReviewState::Submitted | ReviewState::IndependentlyAudited |
            ReviewState::Reproduced | ReviewState::NotReproduced | ReviewState::Inconclusive) {
            return Err(ContractError::InvalidTransition);
        }
        if self.scope.is_empty() { return Err(ContractError::EmptyField("scope")); }
        let mut scopes = BTreeSet::new();
        for s in &self.scope {
            required(s, "scope")?;
            if !scopes.insert(s) { return Err(ContractError::DuplicateScope); }
        }
        let mut ids = BTreeSet::new();
        for f in &self.findings {
            required(&f.finding_id, "finding_id")?;
            required(&f.category, "finding_category")?;
            required(&f.statement, "finding_statement")?;
            required(&f.disposition, "finding_disposition")?;
            if !["INFO", "LOW", "MODERATE", "HIGH", "CRITICAL"].contains(&f.severity.as_str()) {
                return Err(ContractError::InvalidVocabulary);
            }
            if !ids.insert(&f.finding_id) { return Err(ContractError::DuplicateFinding); }
            if f.evidence_artifact_ids.is_empty() ||
                f.evidence_artifact_ids.iter().any(|id| dossier.artifact(id).is_none()) {
                return Err(ContractError::MissingEvidenceReference);
            }
        }
        self.reproduction.validate()?;
        if let Some(log_id) = &self.reproduction.execution_log_artifact_id {
            if dossier.artifact(log_id).is_none() {
                return Err(ContractError::MissingEvidenceReference);
            }
        }
        Ok(())
    }

    /// Validate the report and bind its declared digest to caller-supplied canonical dossier bytes.
    /// The caller must serialize the dossier deterministically before passing these bytes.
    pub fn validate_with_dossier_bytes(
        &self,
        dossier: &ResearchDossier,
        lifecycle: &ReviewLifecycle,
        canonical_dossier_bytes: &[u8],
    ) -> Result<(), ContractError> {
        self.validate(dossier, lifecycle)?;
        verify_artifact_bytes(canonical_dossier_bytes, &self.dossier_digest)
    }
}
pub fn sha256_hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes).iter().map(|b| format!("{b:02x}")).collect()
}
pub fn verify_artifact_bytes(bytes: &[u8], expected: &str) -> Result<(), ContractError> {
    validate_sha256(expected)?;
    if sha256_hex(bytes) == expected.to_ascii_lowercase() { Ok(()) }
    else { Err(ContractError::InvalidSha256) }
}
fn validate_sha256(v: &str) -> Result<(), ContractError> {
    if v.len() != 64 || !v.bytes().all(|b| b.is_ascii_hexdigit()) {
        Err(ContractError::InvalidSha256)
    } else { Ok(()) }
}
fn required(v: &str, name: &'static str) -> Result<(), ContractError> {
    if v.trim().is_empty() { Err(ContractError::EmptyField(name)) } else { Ok(()) }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn dossier() -> ResearchDossier {
        ResearchDossier { schema: DOSSIER_SCHEMA.into(), campaign_id: "riemann-hypothesis".into(),
            revision: 3, source_commit: "0123456789abcdef".into(), authors: vec!["author".into()],
            artifacts: vec![DossierArtifact { artifact_id: "lean-source".into(),
                media_type: "text/plain".into(), locator: "repo://formal/RH.lean".into(),
                sha256: sha256_hex(b"theorem source"), role: "lean_source".into() }],
            declared_limitations: vec!["Finite computation is not proof.".into()] }
    }
    #[test] fn hash_detects_tampering() {
        let digest = sha256_hex(b"original");
        assert!(verify_artifact_bytes(b"original", &digest).is_ok());
        assert_eq!(verify_artifact_bytes(b"tampered", &digest), Err(ContractError::InvalidSha256));
    }
    #[test] fn rejects_duplicate_artifacts() {
        let mut d = dossier(); d.artifacts.push(d.artifacts[0].clone());
        assert_eq!(d.validate(), Err(ContractError::DuplicateArtifact));
    }
    #[test] fn requires_coi_declaration_and_rejects_conflict_or_self_review() {
        let d = dossier();
        let mut r = ReviewerAttestation { reviewer_id: "external".into(),
            expertise: vec!["number_theory".into()], identity_assurance: "UNVERIFIED_SELF_ATTESTED".into(),
            conflict_declaration: ConflictDeclaration::NotDeclared, conflict_details: vec![] };
        assert_eq!(r.validate_for_assignment(&d), Err(ContractError::MissingConflictDeclaration));
        r.conflict_declaration = ConflictDeclaration::DeclaredConflict;
        assert_eq!(r.validate_for_assignment(&d), Err(ContractError::ConflictedReviewer));
        r.reviewer_id = "author".into(); r.conflict_declaration = ConflictDeclaration::DeclaredNone;
        assert_eq!(r.validate_for_assignment(&d), Err(ContractError::ReviewerIsAuthor));
    }
    #[test] fn identity_assurance_remains_explicit() {
        let d = dossier();
        let r = ReviewerAttestation { reviewer_id: "external".into(),
            expertise: vec!["formal_methods".into()], identity_assurance: "UNVERIFIED_SELF_ATTESTED".into(),
            conflict_declaration: ConflictDeclaration::DeclaredNone, conflict_details: vec![] };
        assert!(r.validate_for_assignment(&d).is_ok());
        assert_eq!(r.identity_assurance, "UNVERIFIED_SELF_ATTESTED");
    }
    #[test] fn lifecycle_cannot_skip_conflict_check() {
        let s = ReviewLifecycle { review_id: "r1".into(), reviewer_id: "external".into(),
            dossier_revision: 3, state: ReviewState::Registered };
        assert_eq!(s.transition(ReviewState::Assigned), Err(ContractError::InvalidTransition));
    }
    #[test] fn replay_does_not_upgrade_mathematical_assessment() {
        let r = ReproductionRecord { build: ExecutionReproduction::Reproduced,
            experiment: ExecutionReproduction::Reproduced,
            mathematical_assessment: MathematicalAssessment::NotAssessed,
            environment_digest: Some(sha256_hex(b"env")), input_digest: Some(sha256_hex(b"input")),
            output_digest: Some(sha256_hex(b"output")), execution_log_artifact_id: Some("log".into()) };
        assert!(r.validate().is_ok());
        assert_eq!(r.mathematical_assessment, MathematicalAssessment::NotAssessed);
    }
    #[test] fn experiment_reproduction_requires_full_provenance() {
        let r = ReproductionRecord { build: ExecutionReproduction::NotRun,
            experiment: ExecutionReproduction::Reproduced,
            mathematical_assessment: MathematicalAssessment::NotAssessed,
            environment_digest: None, input_digest: None, output_digest: None,
            execution_log_artifact_id: None };
        assert_eq!(r.validate(), Err(ContractError::InvalidReproductionRecord));
    }
    #[test] fn report_rejects_stale_dossier_revision() {
        let d = dossier();
        let l = ReviewLifecycle { review_id: "r1".into(), reviewer_id: "external".into(),
            dossier_revision: 3, state: ReviewState::Submitted };
        let r = ReviewReport { schema: REVIEW_SCHEMA.into(), report_id: "p1".into(),
            review_id: "r1".into(), reviewer_id: "external".into(), dossier_revision: 2,
            dossier_digest: "a".repeat(64), scope: vec!["formal_audit".into()], findings: vec![],
            reproduction: ReproductionRecord { build: ExecutionReproduction::NotRun,
                experiment: ExecutionReproduction::NotRun,
                mathematical_assessment: MathematicalAssessment::NotAssessed,
                environment_digest: None, input_digest: None, output_digest: None,
                execution_log_artifact_id: None }, conclusion: "INCONCLUSIVE".into(), limitations: vec![] };
        assert_eq!(r.validate(&d, &l), Err(ContractError::DossierRevisionMismatch));
    }
    #[test] fn report_digest_must_match_canonical_dossier_bytes() {
        let d = dossier();
        let l = ReviewLifecycle { review_id: "r1".into(), reviewer_id: "external".into(),
            dossier_revision: 3, state: ReviewState::Submitted };
        let bytes = b"canonical-dossier-snapshot";
        let r = ReviewReport { schema: REVIEW_SCHEMA.into(), report_id: "p2".into(),
            review_id: "r1".into(), reviewer_id: "external".into(), dossier_revision: 3,
            dossier_digest: sha256_hex(bytes), scope: vec!["formal_audit".into()], findings: vec![],
            reproduction: ReproductionRecord { build: ExecutionReproduction::NotRun,
                experiment: ExecutionReproduction::NotRun,
                mathematical_assessment: MathematicalAssessment::NotAssessed,
                environment_digest: None, input_digest: None, output_digest: None,
                execution_log_artifact_id: None }, conclusion: "INCONCLUSIVE".into(), limitations: vec![] };
        assert!(r.validate_with_dossier_bytes(&d, &l, bytes).is_ok());
        assert_eq!(r.validate_with_dossier_bytes(&d, &l, b"tampered-snapshot"),
            Err(ContractError::InvalidSha256));
    }
    #[test] fn reproduced_review_is_not_accepted_as_proven() {
        let s = ReviewLifecycle { review_id: "r1".into(), reviewer_id: "external".into(),
            dossier_revision: 3, state: ReviewState::Reproduced };
        assert_eq!(s.transition(ReviewState::AcceptedAsReview), Err(ContractError::InvalidTransition));
    }
}
