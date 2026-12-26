//! Fail-closed verifier for IMIA independent statement-review receipts.
//! This verifies local byte integrity and version bindings only. It does not
//! authenticate a reviewer, validate the transcription mathematically, or
//! update the campaign ledger.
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

fn fail(message: impl AsRef<str>) -> ! {
    eprintln!("FAIL: {}", message.as_ref());
    std::process::exit(2)
}

fn read_json(path: &Path) -> Value {
    let bytes = fs::read(path)
        .unwrap_or_else(|e| fail(format!("cannot read {}: {e}", path.display())));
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
    let path = root.join(relative);
    if path.is_symlink() || !path.is_file() {
        fail(format!("missing/non-regular file: {relative}"));
    }
    path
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

fn verify(root: &Path, receipt_path: &Path) {
    let receipt = read_json(receipt_path);
    if required_str(&receipt, "schema") != "imia.independent_statement_review_receipt.v1" {
        fail("unsupported receipt schema");
    }
    let campaign = required_str(&receipt, "campaign_id");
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
    let pdf_path = root
        .join("artifacts/millennium/sha256")
        .join(&digest[..2])
        .join(digest);
    if pdf_path.is_symlink() || !pdf_path.is_file() {
        fail("content-addressed PDF bytes are missing or unsafe");
    }
    let pdf_bytes = fs::read(&pdf_path)
        .unwrap_or_else(|e| fail(format!("cannot read PDF bytes: {e}")));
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
    if !signed_at.ends_with('Z') {
        fail("signed_at_utc must be expressed in UTC with trailing Z");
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
}
