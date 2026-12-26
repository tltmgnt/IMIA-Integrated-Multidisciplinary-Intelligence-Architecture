use ed25519_dalek::{Signature, VerifyingKey};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    path::{Component, Path},
    process,
};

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
    let fingerprint = hex(&Sha256::digest(public));
    if fingerprint != key_id {
        fail("public key fingerprint mismatch");
    }
    let key =
        VerifyingKey::from_bytes(&public).unwrap_or_else(|_| fail("invalid Ed25519 public key"));
    key.verify_strict(&bytes, &signature)
        .unwrap_or_else(|_| fail("Ed25519 signature verification failed"));
    println!("ED25519_SIGNATURE: VALID");
    println!("REVIEWER_KEY_ID: {key_id}");
    println!("SIGNED_EVIDENCE_SHA256: {actual}");
    println!(
        "IDENTITY_TRUST: MAINTAINER_REGISTERED_KEY; EXTERNAL IDENTITY VETTING MUST BE RETAINED"
    );
}
