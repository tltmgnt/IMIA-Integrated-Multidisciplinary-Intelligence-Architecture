use ed25519_dalek::{Signer, SigningKey};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::{Path, PathBuf},
    process::Command,
    sync::atomic::{AtomicUsize, Ordering},
};

static NEXT: AtomicUsize = AtomicUsize::new(0);

struct Fixture {
    root: PathBuf,
    receipt: PathBuf,
    evidence: PathBuf,
    signing_key: SigningKey,
    key_id: String,
}

impl Fixture {
    fn new() -> Self {
        let id = NEXT.fetch_add(1, Ordering::Relaxed);
        let root =
            std::env::temp_dir().join(format!("imia-review-signature-{}-{id}", std::process::id()));
        fs::create_dir_all(root.join("research/paper1/review")).unwrap();
        fs::create_dir_all(root.join("evidence")).unwrap();

        let signing_key = SigningKey::from_bytes(&[42u8; 32]);
        let public = signing_key.verifying_key().to_bytes();
        let key_id = hex(&Sha256::digest(public));
        let evidence_bytes = b"independent reviewer evidence v1";
        let evidence = root.join("evidence/review.md");
        fs::write(&evidence, evidence_bytes).unwrap();

        let signature = signing_key.sign(evidence_bytes);
        let registry = json!({
            "schema": "imia.trusted_reviewer_keys.v1",
            "policy": "test fixture only",
            "keys": [{
                "key_id": key_id,
                "reviewer_full_name": "Ada Reviewer",
                "public_key_hex": hex(&public),
                "status": "ACTIVE"
            }]
        });
        fs::write(
            root.join("research/paper1/review/trusted-reviewer-keys.json"),
            serde_json::to_vec_pretty(&registry).unwrap(),
        )
        .unwrap();

        let receipt = root.join("receipt.json");
        let value = json!({
            "reviewer": {
                "full_name": "Ada Reviewer",
                "signing_key_id": key_id
            },
            "evidence_artifact": {
                "path": "evidence/review.md",
                "sha256": hex(&Sha256::digest(evidence_bytes)),
                "signature_algorithm": "Ed25519",
                "signature_hex": hex(&signature.to_bytes())
            }
        });
        fs::write(&receipt, serde_json::to_vec_pretty(&value).unwrap()).unwrap();

        Self {
            root,
            receipt,
            evidence,
            signing_key,
            key_id,
        }
    }

    fn registry(&self) -> PathBuf {
        self.root
            .join("research/paper1/review/trusted-reviewer-keys.json")
    }

    fn read_receipt(&self) -> serde_json::Value {
        serde_json::from_slice(&fs::read(&self.receipt).unwrap()).unwrap()
    }

    fn write_receipt(&self, value: &serde_json::Value) {
        fs::write(&self.receipt, serde_json::to_vec_pretty(value).unwrap()).unwrap();
    }

    fn run(&self) -> std::process::Output {
        Command::new(env!("CARGO_BIN_EXE_verify-review-signature"))
            .arg(&self.root)
            .arg(&self.receipt)
            .output()
            .unwrap()
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn set_registry_status(fixture: &Fixture, status: &str) {
    let mut registry: serde_json::Value =
        serde_json::from_slice(&fs::read(fixture.registry()).unwrap()).unwrap();
    registry["keys"][0]["status"] = json!(status);
    fs::write(
        fixture.registry(),
        serde_json::to_vec_pretty(&registry).unwrap(),
    )
    .unwrap();
}

fn assert_rejected(fixture: &Fixture) {
    let output = fixture.run();
    assert!(
        !output.status.success(),
        "expected rejection, stdout={}, stderr={}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
}

#[test]
fn enrolled_reviewer_signature_over_exact_evidence_bytes_is_accepted() {
    let fixture = Fixture::new();
    let output = fixture.run();
    assert!(
        output.status.success(),
        "stdout={}, stderr={}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
    assert!(String::from_utf8_lossy(&output.stdout).contains("ED25519_SIGNATURE: VALID"));
    assert!(String::from_utf8_lossy(&output.stdout).contains(&fixture.key_id));
}

#[test]
fn modified_evidence_bytes_are_rejected_even_if_digest_is_updated() {
    let fixture = Fixture::new();
    fs::write(&fixture.evidence, b"modified evidence").unwrap();
    let mut receipt = fixture.read_receipt();
    receipt["evidence_artifact"]["sha256"] = json!(hex(&Sha256::digest(b"modified evidence")));
    fixture.write_receipt(&receipt);
    // The digest now matches the changed file, but the original signature does not.
    assert_rejected(&fixture);
}

#[test]
fn unknown_key_is_rejected() {
    let fixture = Fixture::new();
    let mut registry: serde_json::Value =
        serde_json::from_slice(&fs::read(fixture.registry()).unwrap()).unwrap();
    registry["keys"] = json!([]);
    fs::write(
        fixture.registry(),
        serde_json::to_vec_pretty(&registry).unwrap(),
    )
    .unwrap();
    assert_rejected(&fixture);
}

#[test]
fn revoked_or_inactive_key_is_rejected() {
    let fixture = Fixture::new();
    set_registry_status(&fixture, "REVOKED");
    assert_rejected(&fixture);
}

#[test]
fn reviewer_name_must_match_enrolled_identity() {
    let fixture = Fixture::new();
    let mut receipt = fixture.read_receipt();
    receipt["reviewer"]["full_name"] = json!("Different Person");
    fixture.write_receipt(&receipt);
    assert_rejected(&fixture);
}

#[test]
fn receipt_key_fingerprint_must_match_registry_public_key() {
    let fixture = Fixture::new();
    let mut receipt = fixture.read_receipt();
    receipt["reviewer"]["signing_key_id"] = json!("0".repeat(64));
    fixture.write_receipt(&receipt);
    assert_rejected(&fixture);
}

#[test]
fn wrong_signature_is_rejected() {
    let fixture = Fixture::new();
    let mut receipt = fixture.read_receipt();
    receipt["evidence_artifact"]["signature_hex"] = json!("00".repeat(64));
    fixture.write_receipt(&receipt);
    assert_rejected(&fixture);
}

#[test]
fn unsafe_parent_traversal_path_is_rejected() {
    let fixture = Fixture::new();
    let mut receipt = fixture.read_receipt();
    receipt["evidence_artifact"]["path"] = json!("../outside.md");
    fixture.write_receipt(&receipt);
    assert_rejected(&fixture);
}

#[cfg(unix)]
#[test]
fn symlink_evidence_path_is_rejected() {
    use std::os::unix::fs::symlink;
    let fixture = Fixture::new();
    let link = fixture.root.join("evidence/linked.md");
    symlink(Path::new("review.md"), &link).unwrap();
    let mut receipt = fixture.read_receipt();
    receipt["evidence_artifact"]["path"] = json!("evidence/linked.md");
    fixture.write_receipt(&receipt);
    assert_rejected(&fixture);
}
