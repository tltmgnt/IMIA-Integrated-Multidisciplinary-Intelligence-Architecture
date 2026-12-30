//! IRRL-Ω: Independent Research Review Layer contracts.
//! These contracts validate records; they do not authenticate identities,
//! prove theorems, or authorize TECT-X claim-state transitions.
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};

pub mod agentic_controller;
pub mod alr_evidence;
pub mod assurance_manifest;
pub mod autonomous_repair_agent;
pub mod campaign;
pub mod certificate;
pub mod e14_dependency_export;
pub mod e14_source_inventory;
pub mod e15_inventory_verifier;

pub const DOSSIER_SCHEMA: &str = "imia.irrl.dossier.v1";
pub const REVIEW_SCHEMA: &str = "imia.irrl.review-report.v1";

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ContractError {
    EmptyField(&'static str),
    InvalidSha256,
    DuplicateArtifact,
    DuplicateScope,
    DuplicateFinding,
    MissingConflictDeclaration,
    ConflictedReviewer,
    ReviewerIsAuthor,
    DossierRevisionMismatch,
    InvalidTransition,
    MissingEvidenceReference,
    InvalidReproductionRecord,
    InvalidVocabulary,
    MissingArtifactBytes,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DossierArtifact {
    pub artifact_id: String,
    pub media_type: String,
    pub locator: String,
    pub sha256: String,
    pub role: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ResearchDossier {
    pub schema: String,
    pub campaign_id: String,
    pub revision: u64,
    pub source_commit: String,
    pub authors: Vec<String>,
    pub artifacts: Vec<DossierArtifact>,
    pub declared_limitations: Vec<String>,
}

impl ResearchDossier {
    pub fn validate(&self) -> Result<(), ContractError> {
        if self.schema != DOSSIER_SCHEMA {
            return Err(ContractError::EmptyField("schema"));
        }
        required(&self.campaign_id, "campaign_id")?;
        required(&self.source_commit, "source_commit")?;
        if self.revision == 0 || self.artifacts.is_empty() {
            return Err(ContractError::EmptyField("revision/artifacts"));
        }
        let mut ids = BTreeSet::new();
        for artifact in &self.artifacts {
            required(&artifact.artifact_id, "artifact_id")?;
            required(&artifact.media_type, "media_type")?;
            required(&artifact.locator, "locator")?;
            required(&artifact.role, "role")?;
            if !ids.insert(&artifact.artifact_id) {
                return Err(ContractError::DuplicateArtifact);
            }
            validate_sha256(&artifact.sha256)?;
        }
        Ok(())
    }

    pub fn artifact(&self, id: &str) -> Option<&DossierArtifact> {
        self.artifacts
            .iter()
            .find(|artifact| artifact.artifact_id == id)
    }

    /// Verify every dossier artifact against bytes supplied by a trusted ingestion
    /// boundary. Missing bytes fail closed; extra payloads are rejected.
    pub fn verify_artifact_payloads(
        &self,
        payloads: &BTreeMap<String, Vec<u8>>,
    ) -> Result<(), ContractError> {
        self.validate()?;
        if payloads.len() != self.artifacts.len() {
            return Err(ContractError::MissingArtifactBytes);
        }
        for artifact in &self.artifacts {
            let bytes = payloads
                .get(&artifact.artifact_id)
                .ok_or(ContractError::MissingArtifactBytes)?;
            verify_artifact_bytes(bytes, &artifact.sha256)?;
        }
        Ok(())
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConflictDeclaration {
    NotDeclared,
    DeclaredNone,
    DeclaredConflict,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewerAttestation {
    pub reviewer_id: String,
    pub expertise: Vec<String>,
    pub identity_assurance: String,
    pub conflict_declaration: ConflictDeclaration,
    pub conflict_details: Vec<String>,
}

impl ReviewerAttestation {
    pub fn validate_for_assignment(&self, dossier: &ResearchDossier) -> Result<(), ContractError> {
        required(&self.reviewer_id, "reviewer_id")?;
        required(&self.identity_assurance, "identity_assurance")?;
        if self.expertise.is_empty() {
            return Err(ContractError::EmptyField("expertise"));
        }
        match self.conflict_declaration {
            ConflictDeclaration::NotDeclared => {
                return Err(ContractError::MissingConflictDeclaration);
            }
            ConflictDeclaration::DeclaredConflict => {
                return Err(ContractError::ConflictedReviewer);
            }
            ConflictDeclaration::DeclaredNone => {}
        }
        if dossier
            .authors
            .iter()
            .any(|author| author == &self.reviewer_id)
        {
            return Err(ContractError::ReviewerIsAuthor);
        }
        Ok(())
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ReviewState {
    Invited,
    Registered,
    ConflictChecked,
    Assigned,
    EvidenceAccess,
    InProgress,
    Submitted,
    IndependentlyAudited,
    Reproduced,
    NotReproduced,
    Inconclusive,
    GovernanceReview,
    AcceptedAsReview,
    RevisionRequested,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewLifecycle {
    pub review_id: String,
    pub reviewer_id: String,
    pub dossier_revision: u64,
    pub state: ReviewState,
}

impl ReviewLifecycle {
    pub fn transition(&self, next: ReviewState) -> Result<Self, ContractError> {
        use ReviewState::*;
        let allowed = matches!(
            (self.state, next),
            (Invited, Registered)
                | (Registered, ConflictChecked)
                | (ConflictChecked, Assigned)
                | (Assigned, EvidenceAccess)
                | (EvidenceAccess, InProgress)
                | (InProgress, Submitted)
                | (Submitted, IndependentlyAudited)
                | (IndependentlyAudited, Reproduced)
                | (IndependentlyAudited, NotReproduced)
                | (IndependentlyAudited, Inconclusive)
                | (Reproduced, GovernanceReview)
                | (NotReproduced, GovernanceReview)
                | (Inconclusive, GovernanceReview)
                | (GovernanceReview, AcceptedAsReview)
                | (GovernanceReview, RevisionRequested)
                | (RevisionRequested, EvidenceAccess)
        );
        if !allowed {
            return Err(ContractError::InvalidTransition);
        }
        Ok(Self {
            state: next,
            ..self.clone()
        })
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ExecutionReproduction {
    NotRun,
    Reproduced,
    NotReproduced,
    Inconclusive,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MathematicalAssessment {
    NotAssessed,
    ReviewCompleted,
    ObjectionRaised,
    Inconclusive,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReproductionRecord {
    pub build: ExecutionReproduction,
    pub experiment: ExecutionReproduction,
    pub mathematical_assessment: MathematicalAssessment,
    pub environment_digest: Option<String>,
    pub input_digest: Option<String>,
    pub output_digest: Option<String>,
    pub execution_log_artifact_id: Option<String>,
}

impl ReproductionRecord {
    pub fn validate(&self) -> Result<(), ContractError> {
        for digest in [
            &self.environment_digest,
            &self.input_digest,
            &self.output_digest,
        ]
        .into_iter()
        .flatten()
        {
            validate_sha256(digest)?;
        }
        let execution_reproduced = self.build == ExecutionReproduction::Reproduced
            || self.experiment == ExecutionReproduction::Reproduced;
        if execution_reproduced
            && (self.environment_digest.is_none()
                || self.input_digest.is_none()
                || self.output_digest.is_none()
                || self.execution_log_artifact_id.is_none())
        {
            return Err(ContractError::InvalidReproductionRecord);
        }
        if let Some(log_id) = &self.execution_log_artifact_id {
            required(log_id, "execution_log_artifact_id")?;
        }
        // Execution replay never changes mathematical_assessment.
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewFinding {
    pub finding_id: String,
    pub category: String,
    pub severity: String,
    pub statement: String,
    pub evidence_artifact_ids: Vec<String>,
    pub disposition: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReviewReport {
    pub schema: String,
    pub report_id: String,
    pub review_id: String,
    pub reviewer_id: String,
    pub dossier_revision: u64,
    pub dossier_digest: String,
    pub scope: Vec<String>,
    pub findings: Vec<ReviewFinding>,
    pub reproduction: ReproductionRecord,
    pub conclusion: String,
    pub limitations: Vec<String>,
}

impl ReviewReport {
    pub fn validate(
        &self,
        dossier: &ResearchDossier,
        lifecycle: &ReviewLifecycle,
    ) -> Result<(), ContractError> {
        dossier.validate()?;
        if self.schema != REVIEW_SCHEMA {
            return Err(ContractError::EmptyField("schema"));
        }
        for (value, name) in [
            (&self.report_id, "report_id"),
            (&self.review_id, "review_id"),
            (&self.reviewer_id, "reviewer_id"),
            (&self.conclusion, "conclusion"),
        ] {
            required(value, name)?;
        }
        validate_sha256(&self.dossier_digest)?;
        if ![
            "CHALLENGED",
            "REPRODUCED",
            "INCONCLUSIVE",
            "NO_ISSUES_FOUND_WITHIN_SCOPE",
        ]
        .contains(&self.conclusion.as_str())
        {
            return Err(ContractError::InvalidVocabulary);
        }
        if self.dossier_revision != dossier.revision
            || lifecycle.dossier_revision != dossier.revision
        {
            return Err(ContractError::DossierRevisionMismatch);
        }
        if self.review_id != lifecycle.review_id || self.reviewer_id != lifecycle.reviewer_id {
            return Err(ContractError::EmptyField(
                "review/lifecycle identity mismatch",
            ));
        }
        if !matches!(
            lifecycle.state,
            ReviewState::Submitted
                | ReviewState::IndependentlyAudited
                | ReviewState::Reproduced
                | ReviewState::NotReproduced
                | ReviewState::Inconclusive
        ) {
            return Err(ContractError::InvalidTransition);
        }
        if self.scope.is_empty() {
            return Err(ContractError::EmptyField("scope"));
        }
        let mut scopes = BTreeSet::new();
        for scope in &self.scope {
            required(scope, "scope")?;
            if !scopes.insert(scope) {
                return Err(ContractError::DuplicateScope);
            }
        }
        let mut finding_ids = BTreeSet::new();
        for finding in &self.findings {
            required(&finding.finding_id, "finding_id")?;
            required(&finding.category, "finding_category")?;
            required(&finding.statement, "finding_statement")?;
            required(&finding.disposition, "finding_disposition")?;
            if !["INFO", "LOW", "MODERATE", "HIGH", "CRITICAL"].contains(&finding.severity.as_str())
            {
                return Err(ContractError::InvalidVocabulary);
            }
            if !finding_ids.insert(&finding.finding_id) {
                return Err(ContractError::DuplicateFinding);
            }
            if finding.evidence_artifact_ids.is_empty()
                || finding
                    .evidence_artifact_ids
                    .iter()
                    .any(|id| dossier.artifact(id).is_none())
            {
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

    /// Bind the report digest to caller-supplied canonical dossier bytes.
    /// Callers must use a deterministic serialization format.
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
    Sha256::digest(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

pub fn verify_artifact_bytes(bytes: &[u8], expected: &str) -> Result<(), ContractError> {
    validate_sha256(expected)?;
    if sha256_hex(bytes) == expected.to_ascii_lowercase() {
        Ok(())
    } else {
        Err(ContractError::InvalidSha256)
    }
}

fn validate_sha256(value: &str) -> Result<(), ContractError> {
    if value.len() != 64 || !value.bytes().all(|byte| byte.is_ascii_hexdigit()) {
        Err(ContractError::InvalidSha256)
    } else {
        Ok(())
    }
}

fn required(value: &str, name: &'static str) -> Result<(), ContractError> {
    if value.trim().is_empty() {
        Err(ContractError::EmptyField(name))
    } else {
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dossier() -> ResearchDossier {
        ResearchDossier {
            schema: DOSSIER_SCHEMA.into(),
            campaign_id: "riemann-hypothesis".into(),
            revision: 3,
            source_commit: "0123456789abcdef".into(),
            authors: vec!["author".into()],
            artifacts: vec![DossierArtifact {
                artifact_id: "lean-source".into(),
                media_type: "text/plain".into(),
                locator: "repo://formal/RH.lean".into(),
                sha256: sha256_hex(b"theorem source"),
                role: "lean_source".into(),
            }],
            declared_limitations: vec!["Finite computation is not proof.".into()],
        }
    }

    #[test]
    fn hash_detects_tampering() {
        let digest = sha256_hex(b"original");
        assert!(verify_artifact_bytes(b"original", &digest).is_ok());
        assert_eq!(
            verify_artifact_bytes(b"tampered", &digest),
            Err(ContractError::InvalidSha256)
        );
    }

    #[test]
    fn dossier_verification_requires_and_checks_every_artifact() {
        let dossier = dossier();
        let mut payloads = BTreeMap::new();
        payloads.insert("lean-source".into(), b"theorem source".to_vec());
        assert!(dossier.verify_artifact_payloads(&payloads).is_ok());
        payloads.insert("lean-source".into(), b"tampered".to_vec());
        assert_eq!(
            dossier.verify_artifact_payloads(&payloads),
            Err(ContractError::InvalidSha256)
        );
        payloads.clear();
        assert_eq!(
            dossier.verify_artifact_payloads(&payloads),
            Err(ContractError::MissingArtifactBytes)
        );
    }

    #[test]
    fn rejects_duplicate_artifacts() {
        let mut dossier = dossier();
        dossier.artifacts.push(dossier.artifacts[0].clone());
        assert_eq!(dossier.validate(), Err(ContractError::DuplicateArtifact));
    }

    #[test]
    fn requires_conflict_declaration_and_rejects_conflict_or_self_review() {
        let dossier = dossier();
        let mut reviewer = ReviewerAttestation {
            reviewer_id: "external".into(),
            expertise: vec!["number_theory".into()],
            identity_assurance: "UNVERIFIED_SELF_ATTESTED".into(),
            conflict_declaration: ConflictDeclaration::NotDeclared,
            conflict_details: vec![],
        };
        assert_eq!(
            reviewer.validate_for_assignment(&dossier),
            Err(ContractError::MissingConflictDeclaration)
        );
        reviewer.conflict_declaration = ConflictDeclaration::DeclaredConflict;
        assert_eq!(
            reviewer.validate_for_assignment(&dossier),
            Err(ContractError::ConflictedReviewer)
        );
        reviewer.reviewer_id = "author".into();
        reviewer.conflict_declaration = ConflictDeclaration::DeclaredNone;
        assert_eq!(
            reviewer.validate_for_assignment(&dossier),
            Err(ContractError::ReviewerIsAuthor)
        );
    }

    #[test]
    fn identity_assurance_remains_explicit() {
        let dossier = dossier();
        let reviewer = ReviewerAttestation {
            reviewer_id: "external".into(),
            expertise: vec!["formal_methods".into()],
            identity_assurance: "UNVERIFIED_SELF_ATTESTED".into(),
            conflict_declaration: ConflictDeclaration::DeclaredNone,
            conflict_details: vec![],
        };
        assert!(reviewer.validate_for_assignment(&dossier).is_ok());
        assert_eq!(reviewer.identity_assurance, "UNVERIFIED_SELF_ATTESTED");
    }

    #[test]
    fn lifecycle_cannot_skip_conflict_check() {
        let lifecycle = ReviewLifecycle {
            review_id: "r1".into(),
            reviewer_id: "external".into(),
            dossier_revision: 3,
            state: ReviewState::Registered,
        };
        assert_eq!(
            lifecycle.transition(ReviewState::Assigned),
            Err(ContractError::InvalidTransition)
        );
    }

    #[test]
    fn replay_does_not_upgrade_mathematical_assessment() {
        let record = ReproductionRecord {
            build: ExecutionReproduction::Reproduced,
            experiment: ExecutionReproduction::Reproduced,
            mathematical_assessment: MathematicalAssessment::NotAssessed,
            environment_digest: Some(sha256_hex(b"env")),
            input_digest: Some(sha256_hex(b"input")),
            output_digest: Some(sha256_hex(b"output")),
            execution_log_artifact_id: Some("log".into()),
        };
        assert!(record.validate().is_ok());
        assert_eq!(
            record.mathematical_assessment,
            MathematicalAssessment::NotAssessed
        );
    }

    #[test]
    fn either_execution_reproduction_requires_full_provenance() {
        for (build, experiment) in [
            (
                ExecutionReproduction::Reproduced,
                ExecutionReproduction::NotRun,
            ),
            (
                ExecutionReproduction::NotRun,
                ExecutionReproduction::Reproduced,
            ),
        ] {
            let record = ReproductionRecord {
                build,
                experiment,
                mathematical_assessment: MathematicalAssessment::NotAssessed,
                environment_digest: None,
                input_digest: None,
                output_digest: None,
                execution_log_artifact_id: None,
            };
            assert_eq!(
                record.validate(),
                Err(ContractError::InvalidReproductionRecord)
            );
        }
    }

    #[test]
    fn report_rejects_stale_dossier_revision() {
        let dossier = dossier();
        let lifecycle = ReviewLifecycle {
            review_id: "r1".into(),
            reviewer_id: "external".into(),
            dossier_revision: 3,
            state: ReviewState::Submitted,
        };
        let report = ReviewReport {
            schema: REVIEW_SCHEMA.into(),
            report_id: "p1".into(),
            review_id: "r1".into(),
            reviewer_id: "external".into(),
            dossier_revision: 2,
            dossier_digest: "a".repeat(64),
            scope: vec!["formal_audit".into()],
            findings: vec![],
            reproduction: ReproductionRecord {
                build: ExecutionReproduction::NotRun,
                experiment: ExecutionReproduction::NotRun,
                mathematical_assessment: MathematicalAssessment::NotAssessed,
                environment_digest: None,
                input_digest: None,
                output_digest: None,
                execution_log_artifact_id: None,
            },
            conclusion: "INCONCLUSIVE".into(),
            limitations: vec![],
        };
        assert_eq!(
            report.validate(&dossier, &lifecycle),
            Err(ContractError::DossierRevisionMismatch)
        );
    }

    #[test]
    fn report_digest_must_match_canonical_dossier_bytes() {
        let dossier = dossier();
        let lifecycle = ReviewLifecycle {
            review_id: "r1".into(),
            reviewer_id: "external".into(),
            dossier_revision: 3,
            state: ReviewState::Submitted,
        };
        let bytes = b"canonical-dossier-snapshot";
        let report = ReviewReport {
            schema: REVIEW_SCHEMA.into(),
            report_id: "p2".into(),
            review_id: "r1".into(),
            reviewer_id: "external".into(),
            dossier_revision: 3,
            dossier_digest: sha256_hex(bytes),
            scope: vec!["formal_audit".into()],
            findings: vec![],
            reproduction: ReproductionRecord {
                build: ExecutionReproduction::NotRun,
                experiment: ExecutionReproduction::NotRun,
                mathematical_assessment: MathematicalAssessment::NotAssessed,
                environment_digest: None,
                input_digest: None,
                output_digest: None,
                execution_log_artifact_id: None,
            },
            conclusion: "INCONCLUSIVE".into(),
            limitations: vec![],
        };
        assert!(report
            .validate_with_dossier_bytes(&dossier, &lifecycle, bytes)
            .is_ok());
        assert_eq!(
            report.validate_with_dossier_bytes(&dossier, &lifecycle, b"tampered-snapshot"),
            Err(ContractError::InvalidSha256)
        );
    }

    #[test]
    fn reproduced_review_is_not_accepted_as_proven() {
        let lifecycle = ReviewLifecycle {
            review_id: "r1".into(),
            reviewer_id: "external".into(),
            dossier_revision: 3,
            state: ReviewState::Reproduced,
        };
        assert_eq!(
            lifecycle.transition(ReviewState::AcceptedAsReview),
            Err(ContractError::InvalidTransition)
        );
    }
}
