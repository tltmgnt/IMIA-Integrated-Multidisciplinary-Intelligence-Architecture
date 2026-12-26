//! Fail-closed verifier for IMIA independent statement-review receipts.
//! This verifies local byte integrity and version bindings only. It does not
//! authenticate a reviewer, validate the transcription mathematically, or
//! update the campaign ledger.
use ed25519_dalek::{Signature, VerifyingKey};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    path::{Component, Path, PathBuf},
    process::Command,
};

const REGISTER: &str = "research/paper1/official-source-register.json";
const LEDGER: &str = "research/paper1/review/review-receipt-ledger.json";
const MANIFEST: &str = "research/millennium/official_pdf_ingestion_manifest.json";
const TRANSCRIPTION: &str = "research/paper1/STATEMENT_FREEZE_AND_REVIEW.md";
const V2_SCHEMA: &str = "imia.signed_independent_statement_review_receipt.v2";
const V1_SCHEMA: &str = "imia.independent_statement_review_receipt.v1";
const V2_DOMAIN: &[u8] = b"IMIA-INDEPENDENT-REVIEW-RECEIPT-V2\\0";

fn fail(message: impl AsRef<str>) -> ! {
    eprintln!("FAIL: {}", message.as_ref());
    std::process::exit(2)
}

fn read_json(path: &Path) -> Value {
    let bytes =
        fs::read(path).unwrap_or_else(|e| fail(format!("cannot read {}: {e}", path.display())));
    serde_json::from_slice(&bytes)
        .unwrap_or_else(|e| fail(format!("invalid JSON {}: {e}", path.display())))
}

fn sha256(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn valid_hex(value: &str, n: usize) -> bool {
    value.len() == n
        && value
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}

fn safe_relative(value: &str) -> bool {
    let path = Path::new(value);
    !path.as_os_str().is_empty()
        && !path.is_absolute()
        && path
            .components()
            .all(|component| matches!(component, Component::Normal(_)))
}

fn repo_file(root: &Path, relative: &str) -> PathBuf {
    if !safe_relative(relative) {
        fail(format!("unsafe repository-relative path: {relative}"));
    }
    let canonical_root = fs::canonicalize(root)
        .unwrap_or_else(|e| fail(format!("cannot resolve repository root: {e}")));
    let mut cursor = canonical_root.clone();
    for component in Path::new(relative).components() {
        let Component::Normal(part) = component else {
            fail(format!("unsafe repository-relative path: {relative}"));
        };
        cursor.push(part);
        let metadata = fs::symlink_metadata(&cursor)
            .unwrap_or_else(|e| fail(format!("cannot inspect {relative}: {e}")));
        if metadata.file_type().is_symlink() {
            fail(format!(
                "symlinked path component is not permitted: {relative}"
            ));
        }
    }
    let canonical = fs::canonicalize(&cursor)
        .unwrap_or_else(|e| fail(format!("cannot resolve {relative}: {e}")));
    if !canonical.starts_with(&canonical_root)
        || !fs::metadata(&canonical)
            .map(|m| m.is_file())
            .unwrap_or(false)
    {
        fail(format!(
            "missing/non-regular/out-of-repository file: {relative}"
        ));
    }
    canonical
}

fn valid_utc_rfc3339(value: &str) -> bool {
    let bytes = value.as_bytes();
    if bytes.len() < 20
        || bytes[4] != b'-'
        || bytes[7] != b'-'
        || bytes[10] != b'T'
        || bytes[13] != b':'
        || bytes[16] != b':'
        || bytes.last() != Some(&b'Z')
    {
        return false;
    }
    let digits = |range: std::ops::Range<usize>| -> Option<u32> {
        let part = bytes.get(range)?;
        if !part.iter().all(u8::is_ascii_digit) {
            return None;
        }
        std::str::from_utf8(part).ok()?.parse().ok()
    };
    let (Some(year), Some(month), Some(day), Some(hour), Some(minute), Some(second)) = (
        digits(0..4),
        digits(5..7),
        digits(8..10),
        digits(11..13),
        digits(14..16),
        digits(17..19),
    ) else {
        return false;
    };
    if year == 0
        || !(1..=12).contains(&month)
        || !(0..=23).contains(&hour)
        || !(0..=59).contains(&minute)
        || !(0..=59).contains(&second)
    {
        return false;
    }
    let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    let days = match month {
        2 if leap => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    };
    if day == 0 || day > days {
        return false;
    }
    let suffix = &bytes[19..bytes.len() - 1];
    if suffix.is_empty() {
        return true;
    }
    suffix[0] == b'.' && suffix.len() > 1 && suffix[1..].iter().all(u8::is_ascii_digit)
}

fn git_file(root: &Path, commit: &str, path: &str) -> Vec<u8> {
    if !valid_hex(commit, 40) {
        fail("transcription git_commit must be a full lowercase 40-hex SHA");
    }
    let exists = Command::new("git")
        .current_dir(root)
        .args(["cat-file", "-e", &format!("{commit}^{{commit}}")])
        .status()
        .unwrap_or_else(|e| fail(format!("cannot execute git: {e}")));
    if !exists.success() {
        fail("transcription commit is not present in this repository");
    }
    let output = Command::new("git")
        .current_dir(root)
        .args(["show", &format!("{commit}:{path}")])
        .output()
        .unwrap_or_else(|e| fail(format!("git show failed: {e}")));
    if !output.status.success() {
        fail("transcription path does not exist at the pinned commit");
    }
    output.stdout
}

fn required_str<'a>(value: &'a Value, key: &str) -> &'a str {
    value
        .get(key)
        .and_then(Value::as_str)
        .filter(|s| !s.trim().is_empty())
        .unwrap_or_else(|| fail(format!("missing/empty string field: {key}")))
}

fn decode_hex<const N: usize>(value: &str, label: &str) -> [u8; N] {
    if value.len() != 2 * N || value.bytes().any(|byte| byte.is_ascii_uppercase()) {
        fail(format!("invalid {label} hex encoding"));
    }
    let mut bytes = [0u8; N];
    for (index, byte) in bytes.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&value[index * 2..index * 2 + 2], 16)
            .unwrap_or_else(|_| fail(format!("invalid {label} hex encoding")));
    }
    bytes
}

fn reject_signed_payload_floats(value: &Value) {
    match value {
        Value::Number(number) if number.is_f64() => {
            fail("V2 signed payload must not contain floating-point values")
        }
        Value::Array(items) => items.iter().for_each(reject_signed_payload_floats),
        Value::Object(fields) => fields.values().for_each(reject_signed_payload_floats),
        _ => {}
    }
}

fn verify_v2_signature(root: &Path, document: &Value) {
    let payload = document
        .get("payload")
        .filter(|value| value.is_object())
        .unwrap_or_else(|| fail("V2 receipt payload must be an object"));
    let signature_block = &document["signature"];
    if required_str(signature_block, "algorithm") != "Ed25519" {
        fail("V2 signature algorithm must be Ed25519");
    }
    let key_id = required_str(signature_block, "key_id");
    let reviewer_key_id = required_str(&payload["reviewer"], "signing_key_id");
    if key_id != reviewer_key_id {
        fail("V2 signature key ID does not match signed reviewer key ID");
    }
    let reviewer_name = required_str(&payload["reviewer"], "full_name");
    let registry = read_json(
        &root.join("research/paper1/review/trusted-reviewer-keys.json"),
    );
    if registry["schema"] != "imia.trusted_reviewer_keys.v1" {
        fail("unsupported trusted reviewer key registry");
    }
    let keys = registry["keys"]
        .as_array()
        .unwrap_or_else(|| fail("trusted reviewer keys must be an array"));
    let entry = keys
        .iter()
        .find(|entry| entry["key_id"] == key_id)
        .unwrap_or_else(|| fail("V2 reviewer key is not enrolled"));
    if entry["status"] != "ACTIVE" || entry["reviewer_full_name"] != reviewer_name {
        fail("V2 reviewer key is inactive or reviewer name does not match");
    }
    let public_hex = required_str(entry, "public_key_hex");
    let public = decode_hex::<32>(public_hex, "public key");
    if sha256(&public) != key_id {
        fail("V2 public key fingerprint does not match key ID");
    }
    let verifying_key = VerifyingKey::from_bytes(&public)
        .unwrap_or_else(|_| fail("invalid V2 Ed25519 public key"));
    let signature_hex = required_str(signature_block, "signature_hex");
    let signature = Signature::from_bytes(&decode_hex::<64>(signature_hex, "signature"));
    reject_signed_payload_floats(payload);
    let encoded = serde_json::to_vec(payload)
        .unwrap_or_else(|_| fail("cannot serialize V2 signed payload"));
    let mut message = Vec::with_capacity(V2_DOMAIN.len() + encoded.len());
    message.extend_from_slice(V2_DOMAIN);
    message.extend_from_slice(&encoded);
    verifying_key
        .verify_strict(&message, &signature)
        .unwrap_or_else(|_| fail("V2 Ed25519 signed payload verification failed"));
}

fn verify(root: &Path, receipt_path: &Path) {
    let document = read_json(receipt_path);
    let schema = required_str(&document, "schema");
    let receipt = match schema {
        V1_SCHEMA => &document,
        V2_SCHEMA => {
            verify_v2_signature(root, &document);
            let signature = &document["signature"];
            if required_str(signature, "algorithm") != "Ed25519"
                || !valid_hex(required_str(signature, "key_id"), 64)
                || !valid_hex(required_str(signature, "signature_hex"), 128)
            {
                fail(
                    "invalid V2 signature envelope; run verify-review-signature for cryptographic verification",
                );
            }
            document
                .get("payload")
                .filter(|payload| payload.is_object())
                .unwrap_or_else(|| fail("V2 receipt payload must be an object"))
        }
        _ => fail("unsupported receipt schema"),
    };
    let campaign = required_str(receipt, "campaign_id");
    let register = read_json(&root.join(REGISTER));
    let problem = register["problems"]
        .as_object()
        .and_then(|problems| {
            problems
                .values()
                .find(|problem| problem["registry_campaign_id"] == campaign)
        })
        .unwrap_or_else(|| fail(format!("unknown campaign_id: {campaign}")));

    let expected_url = required_str(problem, "url");
    let source = &receipt["source_pdf"];
    if required_str(source, "url") != expected_url {
        fail("source PDF URL does not match official source register");
    }
    let expected_pdf_hash = required_str(source, "sha256");
    if !valid_hex(expected_pdf_hash, 64) {
        fail("invalid source PDF SHA-256");
    }

    let manifest = read_json(&root.join(MANIFEST));
    let records = manifest["records"]
        .as_array()
        .unwrap_or_else(|| fail("manifest records missing"));
    let record = records
        .iter()
        .find(|record| {
            record["transport"]["final_url"] == expected_url
                || record["artifact"]["source_url"] == expected_url
        })
        .unwrap_or_else(|| fail("no ingested official PDF record matches source URL"));
    if record["integrity_verification"]["valid"] != true {
        fail("ingestion manifest does not report valid stored integrity");
    }
    if required_str(&record["artifact"], "sha256") != expected_pdf_hash {
        fail("receipt PDF hash differs from ingestion manifest");
    }

    let storage_uri = required_str(&record["artifact"], "storage_uri");
    let digest = storage_uri
        .strip_prefix("sha256:")
        .unwrap_or_else(|| fail("unexpected PDF storage URI"));
    if digest != expected_pdf_hash {
        fail("content-addressed PDF URI does not match receipt hash");
    }
    let pdf_relative = format!("artifacts/millennium/sha256/{}/{digest}", &digest[..2]);
    let pdf_path = repo_file(root, &pdf_relative);
    let pdf_bytes =
        fs::read(&pdf_path).unwrap_or_else(|e| fail(format!("cannot read PDF bytes: {e}")));
    if sha256(&pdf_bytes) != expected_pdf_hash {
        fail("PDF byte hash mismatch");
    }

    let transcription = &receipt["transcription"];
    if required_str(transcription, "path") != TRANSCRIPTION {
        fail("unexpected transcription path");
    }
    let commit = required_str(transcription, "git_commit");
    let _transcription_bytes = git_file(root, commit, TRANSCRIPTION);

    let reviewer = &receipt["reviewer"];
    for key in [
        "full_name",
        "affiliation",
        "expertise",
        "conflict_of_interest",
    ] {
        required_str(reviewer, key);
    }
    if reviewer["independent_of_transcription_author"] != true
        || reviewer["independent_of_first_pass_auditor"] != true
    {
        fail("reviewer independence declarations must both be true");
    }

    let review = &receipt["review"];
    if review["compared_line_by_line"] != true {
        fail("line-by-line comparison not attested");
    }
    let fidelity = [
        "quantifiers_preserved",
        "hypotheses_preserved",
        "domain_and_normalization_preserved",
        "alternatives_and_exclusions_preserved",
    ];
    let corrections = review["corrections"]
        .as_array()
        .unwrap_or_else(|| fail("review corrections must be an array"));
    let decision = required_str(&receipt, "decision");
    if decision == "ACCEPT" {
        if fidelity.iter().any(|key| review[*key] != true) || !corrections.is_empty() {
            fail("ACCEPT requires all fidelity checks true and no corrections");
        }
    } else if decision != "REQUEST_CORRECTION" {
        fail("unsupported review decision");
    }

    let evidence = &receipt["evidence_artifact"];
    let evidence_relative = required_str(evidence, "path");
    let evidence_hash = required_str(evidence, "sha256");
    if !valid_hex(evidence_hash, 64) {
        fail("invalid review evidence SHA-256");
    }
    let evidence_file = repo_file(root, evidence_relative);
    let evidence_bytes = fs::read(&evidence_file)
        .unwrap_or_else(|e| fail(format!("cannot read review evidence: {e}")));
    if sha256(&evidence_bytes) != evidence_hash {
        fail("signed review evidence byte hash mismatch");
    }
    let signed_at = required_str(evidence, "signed_at_utc");
    if !valid_utc_rfc3339(signed_at) {
        fail("signed_at_utc must be a valid RFC 3339 UTC timestamp (YYYY-MM-DDTHH:MM:SS[.fraction]Z)");
    }
    required_str(evidence, "signature_or_identity_verification");

    let ledger = read_json(&root.join(LEDGER));
    let campaigns = ledger["campaigns"]
        .as_array()
        .unwrap_or_else(|| fail("ledger campaigns missing"));
    let entry = campaigns
        .iter()
        .find(|entry| entry["campaign_id"] == campaign)
        .unwrap_or_else(|| fail("campaign absent from ledger"));
    if entry["status"] != "PENDING" {
        fail("verifier is read-only and only evaluates PENDING ledger entries");
    }
    if !entry["receipt_path"].is_null() || !entry["receipt_sha256"].is_null() {
        fail("ledger already references a receipt; immutable history must not be overwritten");
    }

    println!("INTEGRITY_CHECKS: PASS");
    println!("CAMPAIGN: {campaign}");
    println!("DECISION: {decision}");
    println!(
        "RECEIPT_ELIGIBILITY: {}",
        if decision == "ACCEPT" {
            "ACCEPTANCE_ELIGIBLE_PENDING_HUMAN_GOVERNANCE"
        } else {
            "CORRECTION_REQUIRED_PENDING_HUMAN_GOVERNANCE"
        }
    );
    println!("REVIEWER_IDENTITY: DECLARATION_ONLY_NOT_CRYPTOGRAPHICALLY_AUTHENTICATED");
    println!("LEDGER_MUTATION: NONE");
    println!("MATHEMATICAL_VALIDITY: NOT_ASSESSED");
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 3 {
        eprintln!("Usage: verify-review-receipt <repository-root> <receipt.json>");
        std::process::exit(64);
    }
    verify(Path::new(&args[1]), Path::new(&args[2]));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sha256_known_vector() {
        assert_eq!(
            sha256(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    #[test]
    fn rejects_uppercase_or_wrong_length_hashes() {
        assert!(!valid_hex(&"A".repeat(64), 64));
        assert!(!valid_hex("abcd", 64));
        assert!(valid_hex(&"a".repeat(64), 64));
    }

    #[test]
    fn rejects_path_traversal_and_absolute_paths() {
        assert!(!safe_relative("../secret"));
        assert!(!safe_relative("/etc/passwd"));
        assert!(safe_relative("artifacts/review.pdf"));
    }

    #[test]
    fn validates_full_utc_rfc3339_timestamps() {
        assert!(valid_utc_rfc3339("2024-02-29T23:59:59Z"));
        assert!(valid_utc_rfc3339("2026-12-26T03:04:05.123456Z"));
        assert!(!valid_utc_rfc3339("2025-02-29T23:59:59Z"));
        assert!(!valid_utc_rfc3339("2026-13-01T00:00:00Z"));
        assert!(!valid_utc_rfc3339("2026-12-26T24:00:00Z"));
        assert!(!valid_utc_rfc3339("2026-12-26T03:04:05+00:00"));
        assert!(!valid_utc_rfc3339("not-a-timestampZ"));
    }
}
