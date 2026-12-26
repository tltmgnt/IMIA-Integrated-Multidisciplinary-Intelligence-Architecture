use ed25519_dalek::{Signer, SigningKey};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::PathBuf,
    process::Command,
    sync::atomic::{AtomicUsize, Ordering},
};

static NEXT: AtomicUsize = AtomicUsize::new(0);
const DOMAIN: &[u8] = b"IMIA-INDEPENDENT-REVIEW-RECEIPT-V2\0";

struct Fixture {
    root: PathBuf,
    receipt: PathBuf,
    key_id: String,
    signing_key: SigningKey,
}

impl Fixture {
    fn new() -> Self {
        let id = NEXT.fetch_add(1, Ordering::Relaxed);
        let root = std::env::temp_dir().join(format!(
            "imia-review-receipt-v2-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(root.join("research/paper1/review")).unwrap();
        fs::create_dir_all(root.join("evidence")).unwrap();
        let signing_key = SigningKey::from_bytes(&[73u8; 32]);
        let public = signing_key.verifying_key().to_bytes();
        let key_id = hex(&Sha256::digest(public));
        let evidence_bytes = b"review evidence bytes";
        fs::write(root.join("evidence/review.md"), evidence_bytes).unwrap();
        let registry = json!({
            "schema": "imia.trusted_reviewer_keys.v1",
            "policy": "test only",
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
        let receipt = root.join("receipt-v2.json");
        let fixture = Self {
            root,
            receipt,
            key_id,
            signing_key,
        };
        fixture.write_signed_payload(fixture.payload());
        fixture
    }

    fn payload(&self) -> Value {
        json!({
            "campaign_id": "P1-RH",
            "source_pdf": {"url": "https://example.org/source.pdf", "sha256": "a".repeat(64)},
            "transcription": {"path": "research/paper1/STATEMENT_FREEZE_AND_REVIEW.md", "git_commit": "b".repeat(40)},
            "reviewer": {
                "full_name": "Ada Reviewer",
                "affiliation": "Independent Institute",
                "expertise": "Analytic number theory and formal verification",
                "conflict_of_interest": "No known conflicts declared",
                "independent_of_transcription_author": true,
                "independent_of_first_pass_auditor": true,
                "signing_key_id": self.key_id
            },
            "review": {
                "compared_line_by_line": true,
                "quantifiers_preserved": true,
                "hypotheses_preserved": true,
                "domain_and_normalization_preserved": true,
                "alternatives_and_exclusions_preserved": true,
                "corrections": []
            },
            "decision": "ACCEPT",
            "evidence_artifact": {
                "path": "evidence/review.md",
                "sha256": hex(&Sha256::digest(b"review evidence bytes")),
                "signed_at_utc": "2026-12-26T12:00:00Z",
                "signature_or_identity_verification": "Key possession challenge verified",
            },
            "limitations": ["Signature does not prove mathematical truth"]
        })
    }

    fn write_signed_payload(&self, payload: Value) {
        let mut bytes = DOMAIN.to_vec();
        bytes.extend(serde_json::to_vec(&payload).unwrap());
        let signature = self.signing_key.sign(&bytes);
        let envelope = json!({
            "schema": "imia.signed_independent_statement_review_receipt.v2",
            "payload": payload,
            "signature": {
                "algorithm": "Ed25519",
                "key_id": self.key_id,
                "signature_hex": hex(&signature.to_bytes())
            }
        });
        fs::write(&self.receipt, serde_json::to_vec_pretty(&envelope).unwrap()).unwrap();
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

fn assert_rejected(fixture: &Fixture) {
    let output = fixture.run();
    assert!(
        !output.status.success(),
        "stdout={}, stderr={}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
}

#[test]
fn complete_v2_receipt_envelope_is_accepted() {
    let fixture = Fixture::new();
    let output = fixture.run();
    assert!(
        output.status.success(),
        "stdout={}, stderr={}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("SIGNED_RECEIPT_PAYLOAD: COMPLETE"));
    assert!(stdout.contains("RECEIPT_SCHEMA: imia.signed_independent_statement_review_receipt.v2"));
}

#[test]
fn changing_review_decision_after_signing_is_rejected() {
    let fixture = Fixture::new();
    let mut envelope: Value = serde_json::from_slice(&fs::read(&fixture.receipt).unwrap()).unwrap();
    envelope["payload"]["decision"] = json!("REQUEST_CORRECTION");
    fs::write(
        &fixture.receipt,
        serde_json::to_vec_pretty(&envelope).unwrap(),
    )
    .unwrap();
    assert_rejected(&fixture);
}

#[test]
fn changing_reviewer_scope_or_limitation_after_signing_is_rejected() {
    let fixture = Fixture::new();
    let mut envelope: Value = serde_json::from_slice(&fs::read(&fixture.receipt).unwrap()).unwrap();
    envelope["payload"]["limitations"][0] = json!("No limitations");
    fs::write(
        &fixture.receipt,
        serde_json::to_vec_pretty(&envelope).unwrap(),
    )
    .unwrap();
    assert_rejected(&fixture);
}

#[test]
fn signer_key_id_must_match_the_signed_reviewer_identity() {
    let fixture = Fixture::new();
    let mut envelope: Value = serde_json::from_slice(&fs::read(&fixture.receipt).unwrap()).unwrap();
    envelope["signature"]["key_id"] = json!("0".repeat(64));
    fs::write(
        &fixture.receipt,
        serde_json::to_vec_pretty(&envelope).unwrap(),
    )
    .unwrap();
    assert_rejected(&fixture);
}

#[test]
fn canonical_serialization_is_independent_of_json_whitespace_and_input_key_order() {
    let fixture = Fixture::new();
    let mut envelope: Value = serde_json::from_slice(&fs::read(&fixture.receipt).unwrap()).unwrap();
    let compact = serde_json::to_vec(&envelope).unwrap();
    fs::write(&fixture.receipt, compact).unwrap();
    assert!(fixture.run().status.success());
    // Reformatting the outer envelope cannot affect the signed payload bytes.
    envelope["payload"] =
        serde_json::from_str(&serde_json::to_string(&envelope["payload"]).unwrap()).unwrap();
    fs::write(
        &fixture.receipt,
        serde_json::to_vec_pretty(&envelope).unwrap(),
    )
    .unwrap();
    assert!(fixture.run().status.success());
}

#[test]
fn floating_point_payload_values_are_rejected_as_noncanonical() {
    let fixture = Fixture::new();
    let mut payload = fixture.payload();
    payload["future_numeric_field"] = json!(1.25);
    fixture.write_signed_payload(payload);
    assert_rejected(&fixture);
}
