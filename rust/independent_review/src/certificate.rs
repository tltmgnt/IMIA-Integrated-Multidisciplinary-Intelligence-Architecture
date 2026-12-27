//! Read-only ResearchOS evidence-certificate integrity verifier.
//! A passing result verifies provenance bindings and artifact bytes only. It
//! never establishes mathematical validity or changes a claim state.
use serde_json::Value;
use std::{
    collections::BTreeSet,
    fs,
    path::{Component, Path},
    process::Command,
};

const SCHEMA: &str = "imia.researchos.evidence-certificate.v1";
const CLASSES: &[&str] = &[
    "COMPUTATIONAL_REPRODUCTION",
    "FORMAL_REPLAY",
    "INDEPENDENT_DERIVATION",
    "STATEMENT_FIDELITY_REVIEW",
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CertificateError {
    Io(String),
    InvalidJson,
    MissingField(&'static str),
    InvalidSchema,
    InvalidDigest,
    InvalidCommit,
    UnsafePath,
    DuplicateIdentifier,
    MissingEvidenceClass,
    InvalidEvidenceClass,
    InvalidGovernance,
    InvalidReview,
    ArtifactMismatch(String),
}

fn field<'a>(value: &'a Value, key: &'static str) -> Result<&'a Value, CertificateError> {
    value.get(key).ok_or(CertificateError::MissingField(key))
}
fn string<'a>(value: &'a Value, key: &'static str) -> Result<&'a str, CertificateError> {
    field(value, key)?
        .as_str()
        .filter(|s| !s.trim().is_empty())
        .ok_or(CertificateError::MissingField(key))
}
fn digest_ok(value: &str) -> bool {
    value.len() == 64 && value.bytes().all(|b| b.is_ascii_hexdigit())
}
fn hash(bytes: &[u8]) -> String {
    super::sha256_hex(bytes)
}
fn safe_file(root: &Path, relative: &str) -> Result<Vec<u8>, CertificateError> {
    let path = Path::new(relative);
    if path.as_os_str().is_empty()
        || path.is_absolute()
        || !path.components().all(|c| matches!(c, Component::Normal(_)))
    {
        return Err(CertificateError::UnsafePath);
    }
    let root = fs::canonicalize(root).map_err(|e| CertificateError::Io(e.to_string()))?;
    let mut current = root.clone();
    for component in path.components() {
        let Component::Normal(part) = component else {
            return Err(CertificateError::UnsafePath);
        };
        current.push(part);
        let meta =
            fs::symlink_metadata(&current).map_err(|e| CertificateError::Io(e.to_string()))?;
        if meta.file_type().is_symlink() {
            return Err(CertificateError::UnsafePath);
        }
    }
    let resolved = fs::canonicalize(&current).map_err(|e| CertificateError::Io(e.to_string()))?;
    if !resolved.starts_with(&root) || !resolved.is_file() {
        return Err(CertificateError::UnsafePath);
    }
    fs::read(resolved).map_err(|e| CertificateError::Io(e.to_string()))
}

pub fn verify_certificate(root: &Path, certificate_path: &Path) -> Result<(), CertificateError> {
    let bytes = fs::read(certificate_path).map_err(|e| CertificateError::Io(e.to_string()))?;
    let doc: Value = serde_json::from_slice(&bytes).map_err(|_| CertificateError::InvalidJson)?;
    if string(&doc, "schema")? != SCHEMA {
        return Err(CertificateError::InvalidSchema);
    }
    string(&doc, "certificate_id")?;
    if string(&doc, "certificate_scope")? != "EVIDENCE_INTEGRITY_AND_SCOPE_ONLY" {
        return Err(CertificateError::InvalidSchema);
    }

    let claim = field(&doc, "claim")?;
    string(claim, "claim_id")?;
    string(claim, "statement_version")?;
    let statement = string(claim, "statement")?;
    let statement_digest = string(claim, "statement_sha256")?;
    if !digest_ok(statement_digest)
        || hash(statement.as_bytes()) != statement_digest.to_ascii_lowercase()
    {
        return Err(CertificateError::InvalidDigest);
    }
    string(claim, "domain_and_quantifiers")?;
    string(claim, "model_and_encoding")?;
    string(claim, "intended_scope")?;
    if !field(claim, "assumptions")?
        .as_array()
        .is_some_and(|a| a.iter().all(Value::is_string))
    {
        return Err(CertificateError::MissingField("assumptions"));
    }

    let provenance = field(&doc, "provenance")?;
    let commit = string(provenance, "source_commit")?;
    if commit.len() != 40
        || !commit
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Err(CertificateError::InvalidCommit);
    }
    let exists = Command::new("git")
        .current_dir(root)
        .args(["cat-file", "-e", &format!("{commit}^{{commit}}")])
        .status()
        .map_err(|e| CertificateError::Io(e.to_string()))?;
    if !exists.success() {
        return Err(CertificateError::InvalidCommit);
    }
    let dependencies = field(provenance, "dependencies")?
        .as_array()
        .ok_or(CertificateError::MissingField("dependencies"))?;
    for dep in dependencies {
        string(dep, "name")?;
        string(dep, "version")?;
        let d = string(dep, "sha256")?;
        if !digest_ok(d) {
            return Err(CertificateError::InvalidDigest);
        }
    }
    string(provenance, "originating_artifact")?;

    let required = field(&doc, "required_evidence_classes")?
        .as_array()
        .ok_or(CertificateError::MissingField("required_evidence_classes"))?;
    if required.is_empty() {
        return Err(CertificateError::MissingEvidenceClass);
    }
    let mut required_set = BTreeSet::new();
    for item in required {
        let class = item
            .as_str()
            .ok_or(CertificateError::InvalidEvidenceClass)?;
        if !CLASSES.contains(&class) {
            return Err(CertificateError::InvalidEvidenceClass);
        }
        required_set.insert(class);
    }
    let evidence = field(&doc, "evidence")?
        .as_array()
        .ok_or(CertificateError::MissingField("evidence"))?;
    if evidence.is_empty() {
        return Err(CertificateError::MissingEvidenceClass);
    }
    let mut ids = BTreeSet::new();
    let mut observed = BTreeSet::new();
    for item in evidence {
        let id = string(item, "evidence_id")?;
        if !ids.insert(id) {
            return Err(CertificateError::DuplicateIdentifier);
        }
        let class = string(item, "evidence_class")?;
        if !CLASSES.contains(&class) {
            return Err(CertificateError::InvalidEvidenceClass);
        }
        observed.insert(class);
        let path = string(item, "artifact_path")?;
        let expected = string(item, "sha256")?;
        if !digest_ok(expected) {
            return Err(CertificateError::InvalidDigest);
        }
        let actual = safe_file(root, path)?;
        if hash(&actual) != expected.to_ascii_lowercase() {
            return Err(CertificateError::ArtifactMismatch(id.to_owned()));
        }
        string(item, "scope")?;
        string(item, "independent_method")?;
        string(item, "observed_result")?;
        string(item, "limitations")?;
    }
    if !required_set.is_subset(&observed) {
        return Err(CertificateError::MissingEvidenceClass);
    }

    let review = field(&doc, "independent_review")?;
    string(review, "reviewer_id")?;
    string(review, "review_reference")?;
    if field(review, "conflict_of_interest")?.as_bool() != Some(false)
        || field(review, "independent_of_authors")?.as_bool() != Some(true)
        || field(review, "statement_fidelity_reviewed")?.as_bool() != Some(true)
        || field(review, "evidence_scope_reviewed")?.as_bool() != Some(true)
        || string(review, "verdict")? != "ACCEPT_FOR_EVIDENCE_CERTIFICATION"
    {
        return Err(CertificateError::InvalidReview);
    }
    let governance = field(&doc, "governance")?;
    if field(governance, "automatic_claim_promotion")?.as_bool() != Some(false)
        || field(governance, "mathematical_validity_asserted")?.as_bool() != Some(false)
        || field(governance, "human_authorization_required")?.as_bool() != Some(true)
    {
        return Err(CertificateError::InvalidGovernance);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        fs,
        path::PathBuf,
        process::Command,
        time::{SystemTime, UNIX_EPOCH},
    };

    fn temp_repo() -> std::path::PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let root = std::env::temp_dir().join(format!("imia-cert-{nonce}"));
        fs::create_dir_all(root.join("evidence")).unwrap();
        assert!(Command::new("git")
            .current_dir(&root)
            .args(["init", "-q"])
            .status()
            .unwrap()
            .success());
        fs::write(
            root.join("evidence/result.txt"),
            b"independently reconstructed lemma",
        )
        .unwrap();
        root
    }
    fn make_doc(root: &Path) -> Value {
        let commit = Command::new("git")
            .current_dir(root)
            .args(["rev-parse", "HEAD"])
            .output()
            .unwrap();
        let _ = commit;
        let hash = |s: &[u8]| super::hash(s);
        serde_json::json!({
            "schema": SCHEMA, "certificate_id": "CERT-001",
            "certificate_scope": "EVIDENCE_INTEGRITY_AND_SCOPE_ONLY",
            "claim": {
                "claim_id":"LEMMA-001", "statement_version":"1",
                "statement":"For all n, n + 0 = n.", "statement_sha256":hash(b"For all n, n + 0 = n."),
                "domain_and_quantifiers":"For all natural numbers n",
                "assumptions":["Natural number addition"],
                "model_and_encoding":"Lean Nat addition", "intended_scope":"The stated elementary lemma only"
            },
            "provenance": {
                "source_commit":"", "dependencies":[],
                "originating_artifact":"formal/Example.lean"
            },
            "required_evidence_classes":["INDEPENDENT_DERIVATION","STATEMENT_FIDELITY_REVIEW"],
            "evidence":[{
                "evidence_id":"E1","evidence_class":"INDEPENDENT_DERIVATION",
                "artifact_path":"evidence/result.txt","sha256":hash(b"independently reconstructed lemma"),
                "scope":"Exact statement above","independent_method":"Separate handwritten derivation",
                "observed_result":"Derivation matches statement","limitations":"Illustrative test only"
            },{
                "evidence_id":"E2","evidence_class":"STATEMENT_FIDELITY_REVIEW",
                "artifact_path":"evidence/result.txt","sha256":hash(b"independently reconstructed lemma"),
                "scope":"Exact statement above","independent_method":"Independent comparison",
                "observed_result":"Statement and scope match","limitations":"Illustrative test only"
            }],
            "independent_review":{
                "reviewer_id":"reviewer-2","review_reference":"review://test/2",
                "conflict_of_interest":false,"independent_of_authors":true,
                "statement_fidelity_reviewed":true,"evidence_scope_reviewed":true,
                "verdict":"ACCEPT_FOR_EVIDENCE_CERTIFICATION"
            },
            "governance":{
                "automatic_claim_promotion":false,"mathematical_validity_asserted":false,
                "human_authorization_required":true
            }
        })
    }
    fn commit(root: &Path) -> String {
        Command::new("git")
            .current_dir(root)
            .args([
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "user.name=Test",
                "commit",
                "--allow-empty",
                "-qm",
                "fixture",
            ])
            .status()
            .unwrap();
        String::from_utf8(
            Command::new("git")
                .current_dir(root)
                .args(["rev-parse", "HEAD"])
                .output()
                .unwrap()
                .stdout,
        )
        .unwrap()
        .trim()
        .to_owned()
    }
    fn write_doc(root: &Path, doc: &Value) -> PathBuf {
        let path = root.join("certificate.json");
        fs::write(&path, serde_json::to_vec_pretty(doc).unwrap()).unwrap();
        path
    }

    #[test]
    fn accepts_integrity_complete_certificate_without_claim_promotion() {
        let root = temp_repo();
        let mut doc = make_doc(&root);
        doc["provenance"]["source_commit"] = commit(&root).into();
        let path = write_doc(&root, &doc);
        assert_eq!(verify_certificate(&root, &path), Ok(()));
        let _ = fs::remove_dir_all(root);
    }
    #[test]
    fn rejects_tampered_artifact() {
        let root = temp_repo();
        let mut doc = make_doc(&root);
        doc["provenance"]["source_commit"] = commit(&root).into();
        fs::write(root.join("evidence/result.txt"), b"tampered").unwrap();
        let path = write_doc(&root, &doc);
        assert!(matches!(
            verify_certificate(&root, &path),
            Err(CertificateError::ArtifactMismatch(_))
        ));
        let _ = fs::remove_dir_all(root);
    }
    #[test]
    fn rejects_missing_required_evidence_class() {
        let root = temp_repo();
        let mut doc = make_doc(&root);
        doc["provenance"]["source_commit"] = commit(&root).into();
        doc["evidence"].as_array_mut().unwrap().pop();
        let path = write_doc(&root, &doc);
        assert_eq!(
            verify_certificate(&root, &path),
            Err(CertificateError::MissingEvidenceClass)
        );
        let _ = fs::remove_dir_all(root);
    }
    #[test]
    fn rejects_automatic_promotion_and_conflicted_review() {
        let root = temp_repo();
        let mut doc = make_doc(&root);
        doc["provenance"]["source_commit"] = commit(&root).into();
        doc["governance"]["automatic_claim_promotion"] = serde_json::Value::Bool(true);
        let path = write_doc(&root, &doc);
        assert_eq!(
            verify_certificate(&root, &path),
            Err(CertificateError::InvalidGovernance)
        );
        doc["governance"]["automatic_claim_promotion"] = serde_json::Value::Bool(false);
        doc["independent_review"]["conflict_of_interest"] = serde_json::Value::Bool(true);
        let path = write_doc(&root, &doc);
        assert_eq!(
            verify_certificate(&root, &path),
            Err(CertificateError::InvalidReview)
        );
        let _ = fs::remove_dir_all(root);
    }
}
