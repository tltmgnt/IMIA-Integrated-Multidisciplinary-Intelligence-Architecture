use ed25519_dalek::{Signature, VerifyingKey};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    path::{Component, Path},
    process,
};

const V2_SCHEMA: &str = "imia.signed_independent_statement_review_receipt.v2";
const V2_DOMAIN: &[u8] = b"IMIA-INDEPENDENT-REVIEW-RECEIPT-V2\0";

fn fail(message: &str) -> ! {
    eprintln!("FAIL: {message}");
    process::exit(2);
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn decode<const N: usize>(s: &str, label: &str) -> [u8; N] {
    if s.len() != 2 * N {
        fail("invalid hex length");
    }
    let mut out = [0u8; N];
    for i in 0..N {
        if s.as_bytes()[2 * i..2 * i + 2]
            .iter()
            .any(|b| b.is_ascii_uppercase())
        {
            fail("non-canonical uppercase hex");
        }
        out[i] = u8::from_str_radix(&s[2 * i..2 * i + 2], 16).unwrap_or_else(|_| fail(label));
    }
    out
}

fn evidence_bytes(root: &Path, evidence: &Value) -> (Vec<u8>, String) {
    let rel = evidence["path"]
        .as_str()
        .unwrap_or_else(|| fail("missing evidence path"));
    let p = Path::new(rel);
    if p.is_absolute() || !p.components().all(|c| matches!(c, Component::Normal(_))) {
        fail("unsafe evidence path");
    }
    let base = fs::canonicalize(root).unwrap_or_else(|_| fail("cannot resolve repository root"));
    let mut path = base.clone();
    for c in p.components() {
        let Component::Normal(part) = c else {
            fail("unsafe path")
        };
        path.push(part);
        let m = fs::symlink_metadata(&path).unwrap_or_else(|_| fail("missing evidence path"));
        if m.file_type().is_symlink() {
            fail("symlink evidence path is forbidden");
        }
    }
    let path = fs::canonicalize(path).unwrap_or_else(|_| fail("cannot resolve evidence path"));
    if !path.starts_with(&base) || !path.is_file() {
        fail("evidence path escapes repository or is not a file");
    }
    let bytes = fs::read(&path).unwrap_or_else(|_| fail("cannot read evidence"));
    let actual = hex(&Sha256::digest(&bytes));
    if evidence["sha256"] != actual {
        fail("evidence SHA-256 mismatch");
    }
    (bytes, actual)
}

fn trusted_key(root: &Path, key_id: &str, name: &str) -> VerifyingKey {
    let base = fs::canonicalize(root).unwrap_or_else(|_| fail("cannot resolve repository root"));
    let registry: Value = serde_json::from_slice(
        &fs::read(base.join("research/paper1/review/trusted-reviewer-keys.json"))
            .unwrap_or_else(|_| fail("cannot read trusted key registry")),
    )
    .unwrap_or_else(|_| fail("invalid trusted key registry JSON"));
    if registry["schema"] != "imia.trusted_reviewer_keys.v1" {
        fail("unsupported trusted key registry");
    }
    let keys = registry["keys"]
        .as_array()
        .unwrap_or_else(|| fail("trusted keys must be an array"));
    let entry = keys
        .iter()
        .find(|k| k["key_id"] == key_id)
        .unwrap_or_else(|| fail("reviewer key is not trusted"));
    if entry["status"] != "ACTIVE" || entry["reviewer_full_name"] != name {
        fail("key is inactive or reviewer name mismatch");
    }
    let public_hex = entry["public_key_hex"]
        .as_str()
        .unwrap_or_else(|| fail("missing trusted public key"));
    let public = decode::<32>(public_hex, "invalid public key hex");
    if hex(&Sha256::digest(public)) != key_id {
        fail("public key fingerprint mismatch");
    }
    VerifyingKey::from_bytes(&public).unwrap_or_else(|_| fail("invalid Ed25519 public key"))
}

/// V2 canonicalization contract: serde_json::Value object keys are emitted in
/// lexicographic order (the crate's default Map implementation); compact UTF-8
/// JSON is signed with a domain-separation prefix. V2 payloads must not contain
/// floating-point numbers. Arrays retain order. Strings use serde_json escaping.
fn v2_signing_bytes(payload: &Value) -> Vec<u8> {
    if !payload.is_object() {
        fail("v2 payload must be a JSON object");
    }
    fn reject_floats(value: &Value) {
        match value {
            Value::Number(number) if number.is_f64() => {
                fail("v2 payload must not contain floating-point numbers")
            }
            Value::Array(items) => items.iter().for_each(reject_floats),
            Value::Object(fields) => fields.values().for_each(reject_floats),
            _ => {}
        }
    }
    reject_floats(payload);
    let encoded =
        serde_json::to_vec(payload).unwrap_or_else(|_| fail("cannot canonicalize v2 payload"));
    let mut bytes = Vec::with_capacity(V2_DOMAIN.len() + encoded.len());
    bytes.extend_from_slice(V2_DOMAIN);
    bytes.extend_from_slice(&encoded);
    bytes
}

fn required_string<'a>(value: &'a Value, field: &str) -> &'a str {
    value
        .get(field)
        .and_then(Value::as_str)
        .filter(|s| !s.trim().is_empty())
        .unwrap_or_else(|| fail("missing or empty required signed-payload field"))
}

fn verify_v2(root: &Path, receipt: &Value) {
    if receipt["schema"] != V2_SCHEMA {
        fail("unsupported v2 receipt schema");
    }
    let payload = &receipt["payload"];
    if !payload.is_object() {
        fail("missing v2 signed payload object");
    }
    required_string(payload, "campaign_id");
    required_string(&payload["source_pdf"], "url");
    let source_hash = required_string(&payload["source_pdf"], "sha256");
    if source_hash.len() != 64
        || !source_hash
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        fail("invalid source PDF SHA-256");
    }
    required_string(&payload["transcription"], "path");
    required_string(&payload["transcription"], "git_commit");
    let reviewer_name = required_string(&payload["reviewer"], "full_name");
    let reviewer_key_id = required_string(&payload["reviewer"], "signing_key_id");
    for field in ["affiliation", "expertise", "conflict_of_interest"] {
        required_string(&payload["reviewer"], field);
    }
    for field in [
        "independent_of_transcription_author",
        "independent_of_first_pass_auditor",
    ] {
        if payload["reviewer"][field] != true {
            fail("reviewer independence declarations must be true");
        }
    }
    for field in [
        "compared_line_by_line",
        "quantifiers_preserved",
        "hypotheses_preserved",
        "domain_and_normalization_preserved",
        "alternatives_and_exclusions_preserved",
    ] {
        if !payload["review"][field].is_boolean() {
            fail("review checklist fields must be booleans");
        }
    }
    if payload["review"]["compared_line_by_line"] != true
        || !payload["review"]["corrections"].is_array()
    {
        fail("review comparison attestation or corrections array is invalid");
    }
    let decision = payload["decision"]
        .as_str()
        .unwrap_or_else(|| fail("unsupported review decision"));
    if decision != "ACCEPT" && decision != "REQUEST_CORRECTION" {
        fail("unsupported review decision");
    }
    if decision == "ACCEPT"
        && ([
            "quantifiers_preserved",
            "hypotheses_preserved",
            "domain_and_normalization_preserved",
            "alternatives_and_exclusions_preserved",
        ]
        .iter()
        .any(|field| payload["review"][*field] != true)
            || !payload["review"]["corrections"]
                .as_array()
                .is_some_and(|corrections| corrections.is_empty()))
    {
        fail("ACCEPT requires every fidelity check true and no corrections");
    }
    required_string(&payload["evidence_artifact"], "signed_at_utc");
    required_string(
        &payload["evidence_artifact"],
        "signature_or_identity_verification",
    );
    let signature_block = &receipt["signature"];
    if signature_block["algorithm"] != "Ed25519" {
        fail("signature algorithm must be Ed25519");
    }
    let key_id = signature_block["key_id"]
        .as_str()
        .unwrap_or_else(|| fail("missing signature key_id"));
    if key_id != reviewer_key_id {
        fail("signature key_id does not match signed reviewer signing_key_id");
    }
    let signature_hex = signature_block["signature_hex"]
        .as_str()
        .unwrap_or_else(|| fail("missing signature_hex"));
    let signature = Signature::from_bytes(&decode::<64>(signature_hex, "invalid signature hex"));
    let evidence = &payload["evidence_artifact"];
    let (_bytes, digest) = evidence_bytes(root, evidence);
    let key = trusted_key(root, key_id, reviewer_name);
    key.verify_strict(&v2_signing_bytes(payload), &signature)
        .unwrap_or_else(|_| fail("Ed25519 v2 receipt-envelope signature verification failed"));
    println!("ED25519_SIGNATURE: VALID");
    println!("RECEIPT_SCHEMA: {V2_SCHEMA}");
    println!("REVIEWER_KEY_ID: {key_id}");
    println!("SIGNED_EVIDENCE_SHA256: {digest}");
    println!("SIGNED_RECEIPT_PAYLOAD: COMPLETE");
    println!(
        "IDENTITY_TRUST: MAINTAINER_REGISTERED_KEY; EXTERNAL IDENTITY VETTING MUST BE RETAINED"
    );
}

/// Legacy v1 verification remains available for historical evidence-only receipts.
/// It must not be described as authentication of the complete receipt envelope.
fn verify_v1(root: &Path, receipt: &Value) {
    let reviewer = &receipt["reviewer"];
    let name = reviewer["full_name"]
        .as_str()
        .unwrap_or_else(|| fail("missing reviewer name"));
    let key_id = reviewer["signing_key_id"]
        .as_str()
        .unwrap_or_else(|| fail("missing reviewer signing_key_id"));
    let evidence = &receipt["evidence_artifact"];
    if evidence["signature_algorithm"] != "Ed25519" {
        fail("signature algorithm must be Ed25519");
    }
    let sig_hex = evidence["signature_hex"]
        .as_str()
        .unwrap_or_else(|| fail("missing signature_hex"));
    let signature = Signature::from_bytes(&decode::<64>(sig_hex, "invalid signature hex"));
    let (bytes, actual) = evidence_bytes(root, evidence);
    let key = trusted_key(root, key_id, name);
    key.verify_strict(&bytes, &signature)
        .unwrap_or_else(|_| fail("Ed25519 signature verification failed"));
    println!("ED25519_SIGNATURE: VALID");
    println!("RECEIPT_SCHEMA: LEGACY_V1_EVIDENCE_ONLY");
    println!("REVIEWER_KEY_ID: {key_id}");
    println!("SIGNED_EVIDENCE_SHA256: {actual}");
    println!("SIGNED_RECEIPT_PAYLOAD: NOT_SIGNED_LEGACY_FORMAT");
    println!(
        "IDENTITY_TRUST: MAINTAINER_REGISTERED_KEY; EXTERNAL IDENTITY VETTING MUST BE RETAINED"
    );
}

fn main() {
    let a: Vec<String> = env::args().collect();
    if a.len() != 3 {
        eprintln!("Usage: verify-review-signature <repository-root> <receipt.json>");
        process::exit(64);
    }
    let root = Path::new(&a[1]);
    let receipt: Value =
        serde_json::from_slice(&fs::read(&a[2]).unwrap_or_else(|_| fail("cannot read receipt")))
            .unwrap_or_else(|_| fail("invalid receipt JSON"));
    match receipt["schema"].as_str() {
        Some(V2_SCHEMA) => verify_v2(root, &receipt),
        Some("imia.independent_statement_review_receipt.v1") | None => verify_v1(root, &receipt),
        _ => fail("unsupported receipt schema"),
    }
}
